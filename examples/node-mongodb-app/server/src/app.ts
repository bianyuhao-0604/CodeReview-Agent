import express,{type Request,type Response,type NextFunction} from "express";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import mongoose from "mongoose";
import {Task,User} from "./models";
import {ownerFilter,pagination,taskInput} from "./domain";
export function createApp(secret:string){
 if(secret.length<32)throw Error("JWT secret must contain at least 32 characters");
 const app=express();app.use(express.json({limit:"32kb"}));
 const auth=(req:Request,res:Response,next:NextFunction)=>{try{const header=req.headers.authorization;if(!header?.startsWith("Bearer "))throw Error();const decoded=jwt.verify(header.slice(7),secret,{algorithms:["HS256"]});if(typeof decoded==="string"||typeof decoded.sub!=="string"||!mongoose.isValidObjectId(decoded.sub))throw Error();res.locals.owner=decoded.sub;next();}catch{res.status(401).json({error:"Unauthorized"});}};
 function credentials(body:unknown){
  if(!body||typeof body!=="object")throw Error("Invalid credentials");
  const {email,password}=body as Record<string,unknown>;
  if(typeof email!=="string"||!/^\S+@\S+\.\S+$/.test(email)||email.length>254||typeof password!=="string"||password.length<8||Buffer.byteLength(password)>72)throw Error("Invalid credentials");
  return {email:email.toLowerCase().trim(),password};
 }
 app.post("/api/register",async(req,res)=>{const {email,password}=credentials(req.body);const user=await User.create({email,passwordHash:await bcrypt.hash(password,10)});res.status(201).json({id:user.id});});
 app.post("/api/login",async(req,res)=>{const {email,password}=credentials(req.body);const user=await User.findOne({email});if(!user||!await bcrypt.compare(password,user.passwordHash)){res.status(401).json({error:"Invalid credentials"});return;}res.json({token:jwt.sign({},secret,{subject:user.id,expiresIn:"1h",algorithm:"HS256"})});});
 app.use("/api/tasks",auth);
 app.get("/api/tasks",async(req,res)=>{const {skip,limit}=pagination(req.query.page,req.query.size);const filter=ownerFilter(res.locals.owner);const [items,total,stats]=await Promise.all([Task.find(filter).sort({createdAt:-1,_id:-1}).skip(skip).limit(limit).lean(),Task.countDocuments(filter),Task.aggregate([{$match:{owner:new mongoose.Types.ObjectId(res.locals.owner)}},{$group:{_id:"$status",count:{$sum:1}}}])]);res.json({items,total,stats:Object.fromEntries(stats.map(s=>[s._id,s.count]))});});
 app.post("/api/tasks",async(req,res)=>{const task=await Task.create({...taskInput(req.body),owner:res.locals.owner});res.status(201).json(task);});
 app.patch("/api/tasks/:id",async(req,res)=>{if(!mongoose.isValidObjectId(req.params.id)){res.status(400).json({error:"Invalid ID"});return;}const task=await Task.findOneAndUpdate(ownerFilter(res.locals.owner,req.params.id),{$set:taskInput(req.body,true)},{new:true,runValidators:true});if(!task){res.status(404).json({error:"Not found"});return;}res.json(task);});
 app.delete("/api/tasks/:id",async(req,res)=>{if(!mongoose.isValidObjectId(req.params.id)){res.status(400).json({error:"Invalid ID"});return;}const task=await Task.findOneAndDelete(ownerFilter(res.locals.owner,req.params.id));res.status(task?204:404).end();});
 app.use((err:unknown,_req:Request,res:Response,_next:NextFunction)=>{const code=(err as {code?:number})?.code;res.status(code===11000?409:400).json({error:code===11000?"Account exists":"Invalid request"});});
 return app;
}


import mongoose from "mongoose";
import {priorities,statuses} from "./domain";
const userSchema=new mongoose.Schema({email:{type:String,required:true,unique:true},passwordHash:{type:String,required:true}},{timestamps:true});
const taskSchema=new mongoose.Schema({owner:{type:mongoose.Schema.Types.ObjectId,ref:"User",required:true,index:true},title:{type:String,required:true,maxlength:200},priority:{type:String,enum:priorities,default:"medium"},status:{type:String,enum:statuses,default:"todo"},dueDate:{type:Date,default:null}},{timestamps:true});
taskSchema.index({owner:1,createdAt:-1,_id:-1});
export const User=mongoose.model("User",userSchema);
export const Task=mongoose.model("Task",taskSchema);


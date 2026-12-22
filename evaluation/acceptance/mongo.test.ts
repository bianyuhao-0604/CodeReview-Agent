import {afterAll,beforeAll,test,expect} from "vitest";
import mongoose from "mongoose";
import {writeFileSync} from "node:fs";
import request from "supertest";
import {createApp} from "../work/server/src/app";
import {Task,User} from "../work/server/src/models";
const app=createApp("test-only-secret-not-for-production-123");
let alice:string,bob:string,first:string,second:string;
beforeAll(async()=>{
 await mongoose.connect("mongodb://mongo:27017/repair_benchmark_test",{serverSelectionTimeoutMS:30000});
 await Promise.all([User.init(),Task.init()]);
 await mongoose.connection.dropDatabase();
 await Promise.all([User.createIndexes(),Task.createIndexes()]);
 async function create(email:string){await request(app).post("/api/register").send({email,password:"password123"}).expect(201);return (await request(app).post("/api/login").send({email,password:"password123"}).expect(200)).body.token as string}
 alice=await create("alice@example.test");bob=await create("bob@example.test");
 first=(await request(app).post("/api/tasks").set("Authorization","Bearer "+alice).send({title:"First",status:"todo"}).expect(201)).body._id;
 second=(await request(app).post("/api/tasks").set("Authorization","Bearer "+alice).send({title:"Second",status:"doing"}).expect(201)).body._id;
 await Task.collection.updateOne({_id:new mongoose.Types.ObjectId(first)},{$set:{createdAt:new Date("2025-01-01")}});
 await Task.collection.updateOne({_id:new mongoose.Types.ObjectId(second)},{$set:{createdAt:new Date("2025-02-01")}});
 await request(app).post("/api/tasks").set("Authorization","Bearer "+bob).send({title:"Other"}).expect(201);
 writeFileSync("/tmp/database-observation.json",JSON.stringify({task_count:await Task.countDocuments({}),todo_count:await Task.countDocuments({status:"todo"}),doing_count:await Task.countDocuments({status:"doing"})}));
},45000);
afterAll(async()=>{if(mongoose.connection.readyState===1){await mongoose.connection.dropDatabase();await mongoose.disconnect()}});
test("Mongo pagination and sort",async()=>{const r=await request(app).get("/api/tasks?page=1&size=1").set("Authorization","Bearer "+alice).expect(200);expect(r.body.items.map((t:{_id:string})=>t._id)).toEqual([second])});
test("Mongo count scopes owner",async()=>{const r=await request(app).get("/api/tasks").set("Authorization","Bearer "+alice).expect(200);expect(r.body.total).toBe(2)});
test("Mongo resource statistics",async()=>{const r=await request(app).get("/api/tasks").set("Authorization","Bearer "+alice).expect(200);expect(r.body.stats).toEqual({todo:1,doing:1})});
test("cross-user update denied",async()=>{await request(app).patch("/api/tasks/"+first).set("Authorization","Bearer "+bob).send({title:"wrong"}).expect(404)});
test("cross-user deletion denied",async()=>{await request(app).delete("/api/tasks/"+second).set("Authorization","Bearer "+bob).expect(404)});


test("Mongo unauthenticated access",async()=>{await request(app).get("/api/tasks").expect(401)});

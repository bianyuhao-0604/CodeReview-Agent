import {afterAll,beforeAll,it,expect} from "vitest";
import request from "supertest";
import mongoose from "mongoose";
import {createApp} from "../server/src/app";
const app=createApp("test-only-secret-not-for-production-123");
const uri=process.env.MONGO_TEST_URL;
beforeAll(async()=>{if(uri){const url=new URL(uri);if(url.protocol!=="mongodb:"||!["localhost","127.0.0.1","mongo"].includes(url.hostname)||url.username||url.password||url.search||url.hash)throw Error("Only disposable local MongoDB is allowed");await mongoose.connect(uri,{dbName:"review_benchmark_test_"+crypto.randomUUID().replaceAll("-","")})}});
afterAll(async()=>{if(mongoose.connection.readyState===1&&mongoose.connection.name?.startsWith("review_benchmark_test_")){await mongoose.connection.dropDatabase();await mongoose.disconnect()}});
it.skipIf(!uri)("Mongo user isolation and pagination",async()=>{
 const login=async(email:string)=>{await request(app).post("/api/register").send({email,password:"test-password"}).expect(201);return (await request(app).post("/api/login").send({email,password:"test-password"}).expect(200)).body.token};
 const a=await login("a@example.test"),b=await login("b@example.test");
 const post=await request(app).post("/api/tasks").set("Authorization","Bearer "+a).send({title:"first"}).expect(201);
 await request(app).patch("/api/tasks/"+post.body._id).set("Authorization","Bearer "+b).send({title:"wrong"}).expect(404);
 await request(app).get("/api/tasks").set("Authorization","Bearer "+b).expect(200).expect(r=>{expect(r.body.total).toBe(0)});
 await request(app).get("/api/tasks?page=1&size=1").set("Authorization","Bearer "+a).expect(200).expect(r=>{expect(r.body.items).toHaveLength(1);expect(r.body.total).toBe(1)});
 await request(app).patch("/api/tasks/"+post.body._id).set("Authorization","Bearer "+a).send({title:"updated",status:"doing"}).expect(200).expect(r=>{expect(r.body.title).toBe("updated");expect(r.body.status).toBe("doing")});
 await request(app).get("/api/tasks").set("Authorization","Bearer "+a).expect(200).expect(r=>{expect(r.body.stats.doing).toBe(1);expect(r.body.total).toBe(1)});
 await request(app).get("/api/tasks").expect(401);
 await request(app).delete("/api/tasks/"+post.body._id).set("Authorization","Bearer "+a).expect(204);
 await request(app).get("/api/tasks").set("Authorization","Bearer "+a).expect(200).expect(r=>{expect(r.body.total).toBe(0)});
});


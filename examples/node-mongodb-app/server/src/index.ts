import mongoose from "mongoose";
import {createApp} from "./app";
const uri=process.env.MONGO_URL;
const secret=process.env.JWT_SECRET;
if(!uri||!secret)throw Error("Set MONGO_URL and JWT_SECRET");
await mongoose.connect(uri);
createApp(secret).listen(4000,()=>console.log("Task API ready on 4000"));


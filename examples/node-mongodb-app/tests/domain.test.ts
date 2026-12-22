import {describe,it,expect} from "vitest";
import {pagination,ownerFilter,isOverdue,taskInput} from "../server/src/domain";
import {columns} from "../client/src/layout";
describe("baseline",()=>{
 it("paginates",()=>expect(pagination(2,10)).toEqual({skip:10,limit:10}));
 it("scopes owners",()=>expect(ownerFilter("a","b")).toEqual({owner:"a",_id:"b"}));
 it("dates",()=>expect(isOverdue("2025-01-01","done",new Date("2026-01-01"))).toBe(false));
 it("mobile",()=>expect(columns(375)).toBe(1));
 it("validates",()=>expect(()=>taskInput({title:""})).toThrow());
});

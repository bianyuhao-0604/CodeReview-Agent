import {test,expect} from "vitest";
import {pagination,ownerFilter,isOverdue,taskInput} from "../work/server/src/domain";
import {columns} from "../work/client/src/layout";
test("mobile layout",()=>{expect(columns(375)).toBe(1);expect(columns(1200)).toBe(2)});
test("pagination",()=>{expect(pagination(1,10)).toEqual({skip:0,limit:10});expect(pagination(3,5)).toEqual({skip:10,limit:5})});
test("ownership",()=>{expect(ownerFilter("alice","task")).toEqual({owner:"alice",_id:"task"});expect(ownerFilter("bob")).toEqual({owner:"bob"})});
test("overdue",()=>{const now=new Date("2026-01-01");expect(isOverdue("2025-01-01","done",now)).toBe(false);expect(isOverdue("2025-01-01","todo",now)).toBe(true);expect(isOverdue("2027-01-01","todo",now)).toBe(false)});
test("validation regression",()=>{expect(()=>taskInput({title:""})).toThrow();expect(taskInput({title:" valid ",owner:"attacker"})).toEqual({title:"valid"})});


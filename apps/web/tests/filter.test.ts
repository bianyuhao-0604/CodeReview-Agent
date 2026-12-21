import {describe,it,expect} from "vitest";
import {matchesFinding} from "../src/filter";
describe("finding filters",()=>{
 it("matches all selected criteria",()=>{const f={severity:"high",category:"bug",file_path:"a.py",confidence:.8};expect(matchesFinding(f,"high","bug","a.py",.7)).toBe(true);expect(matchesFinding(f,"high","bug","a.py",.9)).toBe(false);expect(matchesFinding(f,"low","","",0)).toBe(false)});
});

export const statuses = ["todo", "doing", "done"] as const;
export const priorities = ["low", "medium", "high"] as const;
export function pagination(page: unknown, size: unknown) {
  const p=Number(page ?? 1), s=Number(size ?? 10);
  if(!Number.isInteger(p)||p<1||!Number.isInteger(s)||s<1||s>100) throw Error("Invalid pagination");
  return {skip:(p-1)*s,limit:s};
}
export function ownerFilter(owner: string, id?: string) {
  return id ? {owner,_id:id} : {owner};
}
export function isOverdue(due: string | Date | null, status: string, now = new Date()) {
  return due !== null && status !== "done" && new Date(due).getTime() < now.getTime();
}
export function taskInput(body: Record<string,unknown>, partial=false) {
  const output: Record<string,unknown>={};
  if(!partial || "title" in body) {
    if(typeof body.title!=="string"||!body.title.trim()||body.title.length>200) throw Error("Invalid title");
    output.title=body.title.trim();
  }
  if("priority" in body){if(!priorities.includes(body.priority as typeof priorities[number]))throw Error("Invalid priority");output.priority=body.priority;}
  if("status" in body){if(!statuses.includes(body.status as typeof statuses[number]))throw Error("Invalid status");output.status=body.status;}
  if("dueDate" in body){if(body.dueDate!==null&&(typeof body.dueDate!=="string"||!Number.isFinite(Date.parse(body.dueDate))))throw Error("Invalid due date");output.dueDate=body.dueDate;}
  return output;
}


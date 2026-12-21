export function matchesFinding(f:{severity:string;category:string;file_path:string;confidence:number}, severity:string, category:string, path:string, confidence:number):boolean {
 return (!severity || f.severity === severity) && (!category || f.category === category) && (!path || f.file_path === path) && f.confidence >= confidence;
}

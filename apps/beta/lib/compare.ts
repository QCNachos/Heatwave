import {momentum} from "./momentum.ts";

// Compare the same completed hours, denominator and point scale.
export function variants(hours:number[]){
  const input=momentum([{weight:100,hours}]);
  if (!input) throw new RangeError("Expected four complete hourly observations");
  const {level,score}=input.parts[0];
  return {base:level,v2:score,net:level+Math.max(0,hours[3]-hours[0])/3000};
}

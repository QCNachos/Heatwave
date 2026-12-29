// Standalone paper index. Every element represents a consecutive completed hour.
export type Input = { weight:number, hours:number[] };
export type Quote = { index:number, mark:number };
const valid = (x:number) => Number.isFinite(x) && x >= 0 && x <= Number.MAX_SAFE_INTEGER;

export function gains(readings:number[]) {
  if (readings.length !== 5 || !Array.from(readings).every(Number.isSafeInteger)
      || readings.some((x,i)=> !valid(x) || (i>0 && x<readings[i-1]))) return null;
  return readings.slice(1).map((x,i)=>x-readings[i]);
}

export function momentum(inputs:Input[]) {
  if (!inputs.every(x=>Number.isInteger(x.weight) && x.weight>=0 && x.weight<=100)
      || inputs.reduce((sum,x)=>sum+x.weight,0)!==100) return null;
  const parts=[];
  for (const {weight,hours} of inputs) {
    if (!weight) continue;
    if (hours.length!==4 || !Array.from(hours).every(valid)) return null;
    const [a,b,c,d]=hours;
    const level=(b+c+d)/3000;
    const lift=(Math.max(0,b-a)+Math.max(0,c-b)+Math.max(0,d-c))/3000;
    const score=level+lift;
    parts.push({weight,level,lift,change:d-c,score,points:score*weight/100});
  }
  return {parts,index:parts.reduce((sum,x)=>sum+x.points,0)};
}

// Net long demand as a percentage of total open interest. Scenario only.
export function quote(index:number, pressure:number):Quote {
  if (!valid(index) || !Number.isFinite(pressure) || Math.abs(pressure)>100)
    throw new RangeError("Invalid paper quote");
  return {index,mark:index*(1+pressure/2000)};
}

export function funding({mark,index}:Quote) {
  if (index===0 && mark===0) return 0;
  if (!valid(mark) || !valid(index) || !index || !mark) throw new RangeError("Paused quote");
  return Math.max(-0.005,Math.min(0.005,(mark/index-1)/8));
}

// One unit, no leverage. Payer determined at the start of each full hour.
export function settle(path:Quote[],side:1|-1) {
  if (path.length<2 || path.length>7 || (side!==1 && side!==-1)) throw new RangeError("Invalid ticket");
  const rates=Array.from(path,funding);
  if (!path[0].index) throw new RangeError("No activity at entry");
  const start=path[0].mark, end=path[path.length-1].mark;
  const move=side*(end-start);
  const carry=-side*path.slice(0,-1).reduce((sum,q,i)=>sum+q.mark*rates[i],0);
  const fees=(start+end)*0.00025;
  return {move,carry,fees,net:move+carry-fees};
}

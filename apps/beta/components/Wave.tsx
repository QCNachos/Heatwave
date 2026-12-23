// A fixed set of cubic paths keeps the wave crisp at every viewport width.
export default function Wave() {
  return <svg className="wave" viewBox="0 0 1600 720" preserveAspectRatio="none" aria-hidden>
    <defs>
      <linearGradient id="thermal" x1="0" y1="0" x2="1" y2="0">
        <stop stopColor="#ff344e" stopOpacity=".45"/>
        <stop offset=".29" stopColor="#ff633e" stopOpacity=".18"/>
        <stop offset=".55" stopColor="#ff7125" stopOpacity=".95"/>
        <stop offset=".8" stopColor="#ff3a37" stopOpacity=".75"/>
        <stop offset="1" stopColor="#ff7135"/>
      </linearGradient>
    </defs>
    <g stroke="url(#thermal)" fill="none">
      {Array.from({length: 56}, (_, i) => <path key={i}
        d={`M-80 ${422 + i*3.5} C240 ${705-i*3.9} 411 ${610+i*.9} 682 ${432+i*1.1} S1076 ${130+i*10} 1315 ${305+i*3} S1488 ${53+i*6} 1700 ${-4+i*4}`}
        strokeOpacity={.12 + .3*Math.sin((i/55)*Math.PI)} strokeWidth={i%7 === 0 ? 1.3 : .7}/>)}
    </g>
  </svg>;
}

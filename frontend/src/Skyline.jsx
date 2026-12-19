import React from 'react'

function Tree({x,y,k=1,tall=false}) {
  return <g transform={'translate('+x+' '+y+') scale('+k+')'}>
    <ellipse rx="32" ry="4" fill="#1c6359" opacity=".25"/>
    {tall?<path fill="#168476" d="M0 -137Q44 -35 0 -24Q-42 -34 0 -137"/>:<>
      <circle cy="-68" r="40" fill="#62b574"/>
      <circle cx="-21" cy="-54" r="27" fill="#37936c"/><circle cx="18" cy="-54" r="29" fill="#37936c"/>
      <path d="M-32 -42Q0 -65 32 -42Q16 -19 -11 -27Z" fill="#238367"/>
    </>}
    <path d="M0 0V-79M0 -34l-14 -20M0 -45l13 -16" stroke="#134e4a" strokeWidth="4" strokeLinecap="round" fill="none"/>
  </g>
}
function Building({x,h,w,shade}) {
  return <g transform={'translate('+x+' '+(262-h)+')'}>
    <path fill={shade} d={'M0 0h'+w+'v'+h+'H0z'}/>
    <path fill="#13695d" opacity=".16" d={'M0 0h'+w*.28+'v'+h+'H0z'}/>
    <rect x="6" y="-6" width={w-15} height="7" fill={shade}/>
    {Array.from({length:Math.floor((h-4)/17)},(_,i)=><path key={i} stroke="#e9f6d8" opacity=".65" strokeDasharray="7 5" strokeWidth="7" d={'M'+(w*.28+6)+' '+(12+i*17)+'h'+(w*.72-8)}/>)}
  </g>
}
export default function Skyline(){
  return <svg className="skyline" viewBox="0 0 690 350" aria-hidden="true">
    <circle cx="432" cy="147" r="122" fill="#ffda80"/>
    <g fill="#fffef0"><path d="M117 114q4 -11 26 -10q14 -41 47 -14q18 -8 27 12q22 -1 27 12Z"/><path d="M456 77q4 -10 20 -9q20 -36 44 -12q27 -7 33 12q32 2 35 9Z"/></g>
    <path d="M245 62q10 -2 15 7q4 -10 14 -12M290 46q6 -2 11 5q4 -8 12 -8M564 111q8 -3 15 5q4 -9 11 -9" fill="none" stroke="#235f57" strokeWidth="3" strokeLinecap="round"/>
    <path d="M0 259Q164 156 301 214L533 165L690 182V310H0" fill="#a8d9b7"/>
    {[[90,63,52],[144,100,48],[188,76,47],[220,132,50],[270,76,61],[468,115,59],[535,88,44],[586,151,70],[645,111,66]].map(([x,h,w],i)=><Building key={x} x={x} h={h} w={w} shade={['#83c7b2','#a4d8bf','#62b0a2'][i%3]}/>)}
    <g transform="translate(322 97)">
      <path d="M72 0v-52" stroke="#22514b" strokeWidth="2"/>
      <path d="M73 -52h34v7H73z" fill="#fc8b42"/><path d="M73 -45h34v7H73z" fill="white"/><path d="M73 -38h34v7H73z" fill="#177859"/><circle cx="90" cy="-41.5" r="2" fill="#334768"/>
      <path fill="#cf7648" d="M0 162V50h14V26h120v136h-27V105a32 32 0 0 0 -64 0v57Z"/>
      <path fill="#f8b265" d="M18 162V49h110v113h-23V104a31 31 0 0 0 -62 0v58Z"/>
      <path fill="#ffda97" d="M-6 44h150v11H-6zM8 14h126v25H8zM37 5h70v10H37zM50 -2h45v8H50zM10 126h37v9H10zM101 126h35v9h-35z"/>
      <path stroke="#a25638" strokeWidth="5" fill="none" d="M-6 55h150M8 39h126M39 125v-21a35 35 0 0 1 70 0v21"/>
      <path stroke="#c96e42" strokeWidth="4" strokeDasharray="4 4" d="M47 26h51"/>
    </g>
    <path d="M0 258Q85 215 215 243Q315 255 380 245T690 218V350H0Z" fill="#92c962"/>
    {[[155,269,.76],[202,258,.87,true],[280,266,1.03],[472,258,.68,true],[526,271,1.1],[600,256,1.37,true],[662,279,1.35]].map(([x,y,k,tall])=><Tree key={x} {...{x,y,k,tall}}/>)}
    <path d="M0 307Q214 259 417 274T690 267V350H0Z" fill="#f5e6b7"/>
    <path d="M0 323Q210 271 410 287T690 279V350H0Z" fill="#396866"/>
    <path d="M0 337Q236 284 404 303T690 299" stroke="#fff1cc" strokeWidth="4" strokeDasharray="34 21" fill="none"/>
    <g transform="translate(423 229)">
      <ellipse cx="53" cy="81" rx="71" ry="6" fill="#214744" opacity=".5"/>
      <path d="M0 26Q0 0 19 0h49q20 0 24 19l12 30H0Z" fill="#ffa92e"/>
      <path d="M0 29h78l10 20h16q15 0 15 16v6H0Z" fill="#0c7a59"/>
      <path fill="#163f41" d="M15 15h25v23H15zM46 15h21v48H46zM76 15h9l12 29h-9Z"/>
      <path d="M0 51h39" stroke="#fff5bb" strokeWidth="5"/>
      {[21,97].map(x=><g key={x}><circle cx={x} cy="69" r="14" fill="#14363a"/><circle cx={x} cy="69" r="6" fill="#fff4cf"/></g>)}
    </g>
    <path fill="#17634e" d="M0 350v-38q28 -39 61 -18q31 -61 88 -13q60 -6 62 44q66 -27 104 25ZM513 350q22 -36 64 -28q31 -49 66 -22q22 -47 47 -30v80Z"/>
    <Tree x={78} y={311} k={1.36}/>
    <path fill="#0c4f43" d="M0 350v-43q53 -24 87 21q53 -22 90 22ZM589 350q34 -38 60 -25q17 -34 41 -27v52Z"/>
  </svg>
}

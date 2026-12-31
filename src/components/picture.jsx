import { Bubble, DARK, Desk, HAIR, Laptop, Lines, Person, Scene, Stroke, Tile, c } from './art';

// The picture of a personal lesson. The local teacher chooses what is in it (ear/picture.py) and
// the layouts here choose where, with the pieces of art.jsx. The names must match the lists there.

/* ---------- things: bottom center at 0,0, inside w x h. `hang`: on a wall, not on the floor ---------- */

const Dot = ({ x, y, r, fill }) => <circle cx={x} cy={y} r={r} fill={fill} />;
const Check = ({ x = 0, y = 0, s = 1, width = 6, color = c('onaccent') }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}><Stroke d="M-10 0-3 7 10-8" color={color} width={width} /></g>
);
const COG = 'M-6-31H6L8-22 15-19 23-24 31-15 26-8 28 0 31 6 27 16 18 17 13 23 12 31-2 32-7 24-15 21-23 25-31 16-26 8-29 0-31-7-26-16-17-16-9-22Z';

export const PROPS = {
  laptop: { w: 114, h: 62, art: <Laptop x={0} y={-2} w={96} fill={c('speak')} mark={c('onaccent')} /> },
  whiteboard: {
    w: 128, h: 108, hang: true,
    art: (
      <>
        <Stroke d="M-42-24-48-3M42-24 48-3" color={c('soft')} width={6} />
        <rect x="-64" y="-108" width="128" height="86" rx="7" fill={c('panel')} />
        <rect x="-54" y="-98" width="30" height="24" rx="4" fill={c('listen')} />
        <rect x="-54" y="-58" width="30" height="24" rx="4" fill={c('grammar')} />
        <rect x="24" y="-78" width="30" height="24" rx="4" fill={c('talk')} />
        <Stroke d="M-17-86H-2Q6-86 6-76V-66H15M-17-46H-2Q6-46 6-56V-66" width={5} />
      </>
    ),
  },
  calendar: {
    w: 108, h: 100, hang: true,
    art: (
      <>
        <rect x="-54" y="-92" width="108" height="92" rx="8" fill={c('panel')} />
        <path d="M-54-68V-82Q-54-92-44-92H44Q54-92 54-82V-68Z" fill={c('bad')} />
        <Stroke d="M-28-97V-84M28-97V-84" width={6} />
        {[0, 1, 2, 3].map((k) => [0, 1].map((r) => <rect key={`${k}${r}`} x={-44 + k * 23.5} y={-58 + r * 26} width="18" height="19" rx="3.5" fill={c('sunken')} />))}
        <rect x="24" y="-34" width="23" height="25" rx="5" fill={c('good')} />
        <Check x={35.5} y={-21.5} s={0.65} width={7} />
      </>
    ),
  },
  server: {
    w: 82, h: 110,
    art: (
      <>
        <rect x="-41" y="-110" width="82" height="110" rx="7" fill={c('ink')} />
        {[-101, -75, -49].map((y, i) => (
          <g key={y}>
            <rect x="-33" y={y} width="66" height="21" rx="3" fill={i === 0 ? c('listen') : c('panel')} />
            <Lines rows={[[-24, y + 10.5, 22]]} color={i === 0 ? c('onaccent') : c('soft')} />
            <Dot x={22} y={y + 10.5} r={4} fill={i === 0 ? c('onaccent') : c('good')} />
          </g>
        ))}
        <Stroke d="M-22-12H22" color={c('panel')} width={5} />
      </>
    ),
  },
  database: {
    w: 78, h: 92,
    art: (
      <>
        <path d="M-39-78V-14A39 14 0 0 0 39-14V-78Z" fill={c('words')} />
        <path d="M-39-57A39 14 0 0 0 39-57M-39-35A39 14 0 0 0 39-35" fill="none" stroke={c('onaccent')} strokeWidth="5" />
        <ellipse cx="0" cy="-78" rx="39" ry="14" fill={c('words')} stroke={c('onaccent')} strokeWidth="5" />
      </>
    ),
  },
  dashboard: {
    w: 130, h: 106,
    art: (
      <>
        <path d="M-12-26H12V-5H26V0H-26V-5H-12Z" fill={c('soft')} />
        <rect x="-65" y="-106" width="130" height="86" rx="8" fill={c('ink')} />
        <rect x="-57" y="-98" width="114" height="70" rx="3" fill={c('panel')} />
        {[[-45, 18, 'grammar'], [-25, 28, 'grammar'], [-5, 24, 'grammar'], [15, 40, 'speak']].map(([x, h, color]) => <rect key={x} x={x} y={-34 - h} width="13" height={h} rx="2" fill={c(color)} />)}
        <Stroke d="M-42-68-19-78 2-72 38-90M26-90H38V-78" color={c('talk')} width={5} />
        <rect x="35" y="-62" width="13" height="28" rx="2" fill={c('grammar')} />
      </>
    ),
  },
  code: {
    w: 124, h: 94, hang: true,
    art: (
      <>
        <rect x="-62" y="-94" width="124" height="94" rx="8" fill={c('panel')} />
        <path d="M-62-76V-86Q-62-94-54-94H54Q62-94 62-86V-76Z" fill={c('ink')} />
        {[-52, -42, -32].map((x) => <Dot key={x} x={x} y={-85} r={3} fill={c('panel')} />)}
        <rect x="-62" y="-60" width="124" height="18" fill={c('bad-soft')} />
        <rect x="-62" y="-42" width="124" height="18" fill={c('good-soft')} />
        <Lines rows={[[-36, -68, 40], [-36, -13, 54]]} color={c('soft')} />
        <Lines rows={[[-52, -51, 7], [-36, -51, 62]]} color={c('bad')} />
        <Lines rows={[[-52, -33, 7], [-36, -33, 26], [0, -33, 38]]} color={c('good')} />
      </>
    ),
  },
  phone: {
    w: 60, h: 106,
    art: (
      <>
        <rect x="-30" y="-106" width="60" height="106" rx="11" fill={c('ink')} />
        <rect x="-23" y="-93" width="46" height="78" rx="3" fill={c('listen-soft')} />
        <rect x="-17" y="-86" width="29" height="17" rx="6" fill={c('panel')} />
        <rect x="-11" y="-64" width="28" height="17" rx="6" fill={c('listen')} />
        <Dot x={0} y={-30} r={9} fill={c('good')} />
        <Stroke d="M-6-7.5H6" color={c('panel')} width={3.5} />
      </>
    ),
  },
  headset: {
    w: 96, h: 92,
    art: (
      <>
        <path d="M-36-36V-46A36 38 0 0 1 36-46V-36" fill="none" stroke={c('ink')} strokeWidth="9" />
        <Stroke d="M36-20Q36-4 14-6" width={5.5} />
        <rect x="-48" y="-50" width="24" height="38" rx="10" fill={c('talk')} />
        <rect x="24" y="-50" width="24" height="38" rx="10" fill={c('talk')} />
        <rect x="-8" y="-13" width="26" height="13" rx="6.5" fill={c('ink')} />
      </>
    ),
  },
  document: {
    w: 78, h: 100, hang: true,
    art: (
      <>
        <path d="M-39-93Q-39-100-32-100H15L39-76V-7Q39 0 32 0H-32Q-39 0-39-7Z" fill={c('panel')} />
        <path d="M15-100 39-76H21Q15-76 15-82Z" fill={c('listen')} />
        <Lines rows={[[-26, -80, 26]]} color={c('listen')} width={8} />
        <Lines rows={[[-26, -58, 52], [-26, -42, 52], [-26, -26, 32]]} color={c('soft')} />
      </>
    ),
  },
  contract: {
    w: 92, h: 102, hang: true,
    art: (
      <>
        <rect x="-46" y="-102" width="80" height="102" rx="7" fill={c('panel')} />
        <Lines rows={[[-32, -83, 52], [-32, -67, 52], [-32, -51, 32]]} color={c('soft')} />
        <Stroke d="M-32-18C-24-34-18-34-21-21S-9-29-3-20" color={c('listen')} width={4.5} />
        <Dot x={28} y={-18} r={18} fill={c('good')} />
        <Check x={28} y={-17} s={0.85} />
      </>
    ),
  },
  coffee: {
    w: 76, h: 86,
    art: (
      <>
        <Stroke d="M-16-70Q-22-76-16-82M0-70Q-6-76 0-82M16-70Q10-76 16-82" color={c('soft')} width={5} />
        <Stroke d="M20-44H25A10 10 0 0 1 25-22H20" color={c('talk')} width={8} />
        <path d="M-32-56H24V-18Q24-4 10-4H-18Q-32-4-32-18Z" fill={c('talk')} />
        <path d="M-32-40H24V-26H-32Z" fill={c('onaccent')} opacity=".85" />
        <Stroke d="M-34-3H28" width={6} />
      </>
    ),
  },
  food: {
    w: 116, h: 78,
    art: (
      <>
        <Dot x={-22} y={-46} r={17} fill={c('good')} />
        <Dot x={22} y={-46} r={16} fill={c('good')} />
        <Dot x={2} y={-52} r={18} fill={c('bad')} />
        <Dot x={-34} y={-42} r={8} fill={c('warn')} />
        <path d="M-46-42H46Q44-6 14-6H-14Q-44-6-46-42Z" fill={c('grammar')} />
        <path d="M-41-26H41" stroke={c('onaccent')} strokeWidth="5" opacity=".85" />
        <Stroke d="M-52-3H52" width={6} />
        <Stroke d="M34-52 50-74" color={c('soft')} width={5} />
      </>
    ),
  },
  bell: {
    w: 92, h: 66,
    art: (
      <>
        <rect x="-8" y="-66" width="16" height="16" rx="7" fill={c('ink')} />
        <path d="M-38-14A38 40 0 0 1 38-14Z" fill={c('warn')} />
        <Stroke d="M-22-24Q-18-38-6-42" color={c('onaccent')} width={5} />
        <rect x="-46" y="-13" width="92" height="13" rx="6.5" fill={c('ink')} />
      </>
    ),
  },
  bed: {
    w: 134, h: 78,
    art: (
      <>
        <Stroke d="M-60-74V-3M60-36V-3" width={9} />
        <rect x="-50" y="-55" width="38" height="24" rx="9" fill={c('panel')} />
        <path d="M-58-32H56Q62-32 62-26V-12H-58Z" fill={c('panel')} />
        <path d="M-12-36Q-12-50 2-50H46Q62-50 62-34V-12H-12Z" fill={c('listen')} />
        <path d="M-12-36H6V-12H-12Z" fill={DARK} opacity=".16" />
      </>
    ),
  },
  airplane: {
    w: 142, h: 86, hang: true,
    art: (
      <>
        <path d="M-60-44-70-80H-54L-30-50Z" fill={c('listen')} />
        <path d="M-64-46Q-66-56-54-56H30Q58-56 69-38 70-26 46-26H-34Q-56-28-64-46Z" fill={c('panel')} />
        <path d="M-60-38Q-52-26-34-26H46Q62-26 67-33L-60-38Z" fill={c('listen')} />
        {[-32, -16, 0, 16].map((x) => <rect key={x} x={x} y="-50" width="8" height="9" rx="3" fill={c('ink')} />)}
        <path d="M38-50H54L62-41H38Z" fill={c('ink')} />
        <path d="M-6-34H20L-10 0H-26Z" fill={c('ink')} />
      </>
    ),
  },
  suitcase: {
    w: 72, h: 106,
    art: (
      <>
        <Stroke d="M-15-76V-102H15V-76" color={c('soft')} width={7} />
        <rect x="-36" y="-80" width="72" height="72" rx="11" fill={c('words')} />
        <Stroke d="M-16-66V-22M0-66V-22M16-66V-22" color={c('onaccent')} width={4.5} opacity=".75" />
        <Dot x={-20} y={-5} r={6} fill={c('ink')} />
        <Dot x={20} y={-5} r={6} fill={c('ink')} />
      </>
    ),
  },
  passport: {
    w: 84, h: 104, hang: true,
    art: (
      <>
        <g transform="translate(16 -54) rotate(12)">
          <rect x="-20" y="-50" width="42" height="84" rx="4" fill={c('panel')} />
          <Lines rows={[[4, -38, 8], [4, -26, 8], [4, -14, 8]]} color={c('soft')} width={4.5} />
        </g>
        <rect x="-42" y="-92" width="66" height="92" rx="7" fill={c('grammar')} />
        <g fill="none" stroke={c('onaccent')} strokeWidth="4">
          <circle cx="-9" cy="-54" r="19" /><ellipse cx="-9" cy="-54" rx="8" ry="19" /><path d="M-28-54H10" />
        </g>
        <Lines rows={[[-23, -17, 28]]} color={c('onaccent')} />
      </>
    ),
  },
  taxi: {
    w: 134, h: 78,
    art: (
      <>
        <rect x="-16" y="-78" width="28" height="13" rx="3" fill={c('ink')} />
        <path d="M-40-40-28-62Q-26-66-20-66H18Q24-66 28-62L44-40Z" fill={c('warn')} />
        <path d="M-27-42-19-56H-4V-42ZM5-42V-56H18L29-42Z" fill={c('panel')} />
        <path d="M-66-32Q-66-42-56-42H48Q66-42 66-26V-14H-66Z" fill={c('warn')} />
        {[-24, -8, 8].map((x) => <rect key={x} x={x} y="-34" width="8" height="8" fill={c('ink')} />)}
        {[-36, 36].map((x) => <g key={x}><Dot x={x} y={-14} r={14} fill={c('ink')} /><Dot x={x} y={-14} r={5.5} fill={c('panel')} /></g>)}
      </>
    ),
  },
  clock: {
    w: 94, h: 94, hang: true,
    art: (
      <>
        <circle cx="0" cy="-47" r="42" fill={c('panel')} stroke={c('ink')} strokeWidth="9" />
        <Stroke d="M0-79V-76M0-18V-15M-32-47H-29M29-47H32" color={c('soft')} width={5} />
        <Stroke d="M0-70V-47L17-36" color={c('bad')} width={7} />
      </>
    ),
  },
  warning: {
    w: 108, h: 96,
    art: (
      <>
        <path d="M0-88 46-8H-46Z" fill={c('bad')} stroke={c('bad')} strokeWidth="14" strokeLinejoin="round" />
        <Stroke d="M0-62V-36" color={c('onaccent')} width={10} />
        <Dot x={0} y={-18} r={6} fill={c('onaccent')} />
      </>
    ),
  },
  bug: {
    w: 104, h: 100, hang: true,
    art: (
      <>
        <Stroke d="M-26-58-44-70V-80M26-58 44-70V-80M-28-40H-48M28-40H48M-24-22-42-10V-2M24-22 42-10V-2" width={6.5} />
        <Stroke d="M-8-82-16-95M8-82 16-95" width={5} />
        <path d="M-20-66A20 20 0 0 1 20-66Z" fill={c('ink')} />
        <path d="M-30-62H30V-36Q30-2 0-2T-30-36Z" fill={c('bad')} />
        <Stroke d="M0-60V-4" color={c('onaccent')} width={5} />
        {[[-15, -45], [15, -45], [-13, -24], [13, -24]].map(([x, y]) => <Dot key={`${x}${y}`} x={x} y={y} r={5} fill={c('onaccent')} />)}
      </>
    ),
  },
  lock: {
    w: 80, h: 100,
    art: (
      <>
        <path d="M-22-54V-70A22 22 0 0 1 22-70V-54" fill="none" stroke={c('ink')} strokeWidth="10" />
        <rect x="-40" y="-60" width="80" height="60" rx="10" fill={c('grammar')} />
        <Dot x={0} y={-35} r={9} fill={c('onaccent')} />
        <Stroke d="M0-33V-17" color={c('onaccent')} width={7} />
      </>
    ),
  },
  money: {
    w: 118, h: 80,
    art: (
      <>
        <rect x="-44" y="-78" width="96" height="54" rx="6" fill={c('good')} />
        <rect x="-44" y="-78" width="96" height="54" rx="6" fill={DARK} opacity=".3" />
        <rect x="-56" y="-64" width="98" height="58" rx="6" fill={c('good')} />
        <circle cx="-7" cy="-35" r="16" fill={c('onaccent')} />
        <Stroke d="M-1-41Q-7-45-12-41T-7-35-2-29-13-29M-7-48V-22" color={c('good')} width={3.6} />
        <Dot x={-44} y={-35} r={4} fill={c('onaccent')} />
        {[-8, -20, -32].map((y) => <rect key={y} x="24" y={y} width="34" height="10" rx="5" fill={c('warn')} stroke={c('panel')} strokeWidth="2" />)}
      </>
    ),
  },
  trophy: {
    w: 100, h: 104,
    art: (
      <>
        <path d="M-28-86H-44Q-44-56-20-52M28-86H44Q44-56 20-52" fill="none" stroke={c('warn')} strokeWidth="8" strokeLinejoin="round" />
        <path d="M-30-100H30V-72Q30-42 0-42T-30-72Z" fill={c('warn')} />
        <path d="M-6-46H6V-20H-6Z" fill={c('warn')} />
        <rect x="-28" y="-20" width="56" height="20" rx="5" fill={c('ink')} />
        <path d="M0-91 5.3-80.3 17-78.5 8.5-70.2 10.5-58.6 0-64-10.5-58.6-8.5-70.2-17-78.5-5.3-80.3Z" fill={c('onaccent')} />
      </>
    ),
  },
  map: {
    w: 128, h: 100, hang: true,
    art: (
      <>
        <path d="M-64-76-22-88V-6L-64 0Z" fill={c('panel')} />
        <path d="M-22-88 22-76V0L-22-6Z" fill={c('line')} />
        <path d="M22-76 64-88V-6L22 0Z" fill={c('panel')} />
        <Stroke d="M-50-18Q-34-46-14-34T28-32" color={c('listen')} width={6} strokeDasharray="1 11" />
        <path d="M36-26Q14-52 14-72A22 22 0 0 1 58-72Q58-52 36-26Z" fill={c('bad')} />
        <Dot x={36} y={-72} r={8} fill={c('onaccent')} />
      </>
    ),
  },
  building: {
    w: 116, h: 124,
    art: (
      <>
        <rect x="6" y="-84" width="52" height="84" rx="4" fill={c('speak')} />
        <rect x="-58" y="-124" width="70" height="124" rx="5" fill={c('listen')} />
        {[-110, -88, -66, -44].map((y) => [-46, -29, -12].map((x) => <rect key={`${x}${y}`} x={x} y={y} width="11" height="13" rx="2" fill={c('onaccent')} opacity={(x + y) % 3 ? 0.9 : 0.45} />))}
        {[-68, -46, -24].map((y) => [22, 38].map((x) => <rect key={`${x}${y}`} x={x} y={y} width="10" height="12" rx="2" fill={c('onaccent')} opacity=".85" />))}
        <path d="M-32 0V-18Q-32-24-26-24H-20Q-14-24-14-18V0Z" fill={c('ink')} />
      </>
    ),
  },
  house: {
    w: 120, h: 104,
    art: (
      <>
        <rect x="24" y="-94" width="14" height="34" fill={c('soft')} />
        <path d="M-44-58H44V0H-44Z" fill={c('panel')} />
        <path d="M0-100-56-54H56Z" fill={c('words')} stroke={c('words')} strokeWidth="8" strokeLinejoin="round" />
        <path d="M-32 0V-32Q-32-38-26-38H-14Q-8-38-8-32V0Z" fill={c('speak')} />
        <rect x="8" y="-38" width="25" height="22" rx="3" fill={c('listen')} />
        <Stroke d="M20.5-37V-17M9-27H32" color={c('panel')} width={3.5} />
      </>
    ),
  },
  cart: {
    w: 116, h: 98,
    art: (
      <>
        <rect x="-20" y="-96" width="30" height="34" rx="4" fill={c('words')} />
        <rect x="14" y="-86" width="26" height="26" rx="4" fill={c('grammar')} />
        <path d="M-37-66H54L44-28H-28Z" fill={c('speak')} />
        <Stroke d="M-14-56-10-38M8-56V-38M32-56 28-38" color={c('onaccent')} width={5} />
        <Stroke d="M-55-84H-42L-24-18H42" width={7} />
        <Dot x={-16} y={-8} r={8} fill={c('ink')} />
        <Dot x={34} y={-8} r={8} fill={c('ink')} />
      </>
    ),
  },
  package: {
    w: 100, h: 84,
    art: (
      <>
        <rect x="-46" y="-62" width="92" height="62" rx="5" fill={c('words')} />
        <rect x="-50" y="-84" width="100" height="28" rx="5" fill={c('words')} />
        <path d="M-46-56H46V-50H-46Z" fill={DARK} opacity=".25" />
        <path d="M-11-84H11V-38L0-46-11-38Z" fill={c('panel')} />
        <Stroke d="M18-14H34M22-26V-23M30-26V-23" color={c('onaccent')} width={5} />
      </>
    ),
  },
  mail: {
    w: 112, h: 80, hang: true,
    art: (
      <>
        <rect x="-56" y="-74" width="106" height="74" rx="8" fill={c('panel')} />
        <Stroke d="M-46-64-3-30 40-64" color={c('listen')} width={7} />
        <Dot x={46} y={-68} r={12} fill={c('bad')} />
      </>
    ),
  },
  gears: {
    w: 122, h: 104, hang: true,
    art: (
      <>
        <g transform="translate(-20 -62) scale(1.250)"><path d={COG} fill={c('grammar')} stroke={c('grammar')} strokeWidth="3" strokeLinejoin="round" /><circle r="11" fill={c('onaccent')} /></g>
        <g transform="translate(36 -25) rotate(16) scale(.76)"><path d={COG} fill={c('words')} stroke={c('words')} strokeWidth="3" strokeLinejoin="round" /><circle r="11" fill={c('onaccent')} /></g>
      </>
    ),
  },
  rocket: {
    w: 84, h: 122, hang: true,
    art: (
      <>
        <path d="M-13-28H13Q12-8 0 0-12-8-13-28Z" fill={c('warn')} />
        <path d="M-22-60-40-40V-20L-18-32ZM22-60 40-40V-20L18-32Z" fill={c('talk')} />
        <path d="M0-122Q26-98 26-66 26-44 17-26H-17Q-26-44-26-66-26-98 0-122Z" fill={c('panel')} />
        <path d="M0-122Q15-108 21.5-90H-21.5Q-15-108 0-122Z" fill={c('talk')} />
        <circle cx="0" cy="-66" r="11" fill={c('listen')} stroke={c('ink')} strokeWidth="5" />
      </>
    ),
  },
  // Hobbies, travel, health, home and family.
  guitar: {
    w: 76, h: 124,
    art: (
      <g transform="translate(-6 0) rotate(12)">
        <Stroke d="M10-66V-112" color={c('ink')} width={9} />
        <path d="M2-124H18L16-106H4Z" fill={c('ink')} stroke={c('ink')} strokeWidth="4" strokeLinejoin="round" />
        <path d="M10-76C28-76 33-66 28-56 26-50 30-47 35-40 44-22 34-4 10-4S-24-22-15-40C-10-47-6-50-8-56-13-66-8-76 10-76Z" fill={c('words')} />
        <Dot x={10} y={-48} r={10} fill={c('ink')} />
        <Stroke d="M-1-20H21" width={6} />
        <Stroke d="M10-100V-22" color={c('onaccent')} width={2.5} />
      </g>
    ),
  },
  camera: {
    w: 112, h: 82,
    art: (
      <>
        <path d="M-24-66-16-82H16L24-66Z" fill={c('ink')} stroke={c('ink')} strokeWidth="4" strokeLinejoin="round" />
        <rect x="-56" y="-68" width="112" height="68" rx="10" fill={c('ink')} />
        <rect x="-56" y="-50" width="112" height="34" fill={c('speak')} />
        <circle cx="0" cy="-33" r="25" fill={c('panel')} />
        <circle cx="0" cy="-33" r="17" fill={c('listen')} />
        <Dot x={6} y={-39} r={5} fill={c('panel')} />
        <rect x="32" y="-62" width="14" height="7" rx="3" fill={c('warn')} />
      </>
    ),
  },
  ball: {
    w: 92, h: 92,
    art: (
      <>
        <circle cx="0" cy="-46" r="43" fill={c('panel')} stroke={c('ink')} strokeWidth="6" />
        <path d="M0-63 16-51 10-32H-10L-16-51Z" fill={c('ink')} stroke={c('ink')} strokeWidth="4" strokeLinejoin="round" />
        <Stroke d="M0-64V-80M17-51 33-57M10-31 20-17M-10-31-20-17M-17-51-33-57" width={5} />
        <path d="M-13-86H13L0-76ZM40-62 42-38 31-52ZM29-11 11-4 18-20ZM-29-11-11-4-18-20ZM-40-62-42-38-31-52Z" fill={c('ink')} />
      </>
    ),
  },
  bicycle: {
    w: 136, h: 92,
    art: (
      <>
        {[-40, 40].map((x) => <g key={x}><circle cx={x} cy="-27" r="23.5" fill="none" stroke={c('ink')} strokeWidth="7" /><Dot x={x} y={-27} r={5} fill={c('ink')} /></g>)}
        <Stroke d="M-40-27-20-64H24L-4-27ZM-20-64-4-27M40-27 22-76" color={c('talk')} width={6.5} />
        <Stroke d="M-20-64-24-76M-35-78H-13M22-76 20-86H34Q42-86 40-77" width={7} />
      </>
    ),
  },
  umbrella: {
    w: 116, h: 110,
    art: (
      <>
        <Stroke d="M0-104V-14Q0-3 11-3T22-14" width={7} />
        <path d="M-58-46Q-54-100 0-100T58-46Q48-56 38-46 28-56 19-46 9-56 0-46-9-56-19-46-28-56-38-46-48-56-58-46Z" fill={c('grammar')} />
        <path d="M-19-46Q-18-84 0-100 18-84 19-46 9-56 0-46-9-56-19-46Z" fill={c('talk')} />
      </>
    ),
  },
  plant: {
    w: 86, h: 112,
    art: (
      <>
        <path d="M0-40Q-6-94-2-112 26-90 6-40ZM-4-40Q-44-54-42-92-6-84 2-40ZM2-40Q10-78 42-84 46-50 4-38Z" fill={c('good')} />
        <Stroke d="M0-42V-88M-6-46-28-74M8-46 28-70" color={c('onaccent')} width={3.5} opacity=".6" />
        <path d="M-26-34H26L19 0H-19Z" fill={c('words')} />
        <rect x="-31" y="-42" width="62" height="14" rx="4" fill={c('words')} />
        <path d="M-27-28H27L26-23H-26Z" fill={DARK} opacity=".25" />
      </>
    ),
  },
  stroller: {
    w: 108, h: 104,
    art: (
      <>
        <Stroke d="M-50-82H-40L-30-60M-28-34 24-10M26-34-20-10" width={6.5} />
        <path d="M-34-62H42Q42-28 8-28T-34-62Z" fill={c('listen')} />
        <path d="M2-62V-102Q42-102 42-62Z" fill={c('grammar')} />
        <path d="M-34-62H42" stroke={c('panel')} strokeWidth="6" strokeLinecap="round" />
        {[-24, 28].map((x) => <g key={x}><Dot x={x} y={-11} r={11} fill={c('ink')} /><Dot x={x} y={-11} r={4} fill={c('panel')} /></g>)}
      </>
    ),
  },
  tooth: {
    w: 84, h: 98, hang: true,
    art: (
      <>
        <path d="M0-86C14-96 42-96 40-64 39-44 33-38 30-18 28-2 16-4 13-18 10-34 8-38 0-38S-10-34-13-18C-16-4-28-2-30-18-33-38-39-44-40-64-42-96-14-96 0-86Z" fill={c('panel')} stroke={c('listen')} strokeWidth="6" strokeLinejoin="round" />
        <Stroke d="M-26-66Q-25-78-15-79" color={c('listen')} width={5.5} />
      </>
    ),
  },
  grill: {
    w: 104, h: 106,
    art: (
      <>
        <Stroke d="M-20-94Q-26-99-20-105M0-94Q-6-99 0-105M20-94Q14-99 20-105" color={c('soft')} width={5} />
        <Stroke d="M-20-40-34-4M20-40 34-4M-27-20H27" width={6.5} />
        <path d="M-46-60H46Q42-26 0-26T-46-60Z" fill={c('bad')} />
        <rect x="-38" y="-82" width="34" height="16" rx="8" fill={c('words')} />
        <rect x="4" y="-82" width="34" height="16" rx="8" fill={c('words')} />
        <Stroke d="M-28-78-24-70M-18-78-14-70M14-78 18-70M24-78 28-70" color={c('onaccent')} width={3} />
        <Stroke d="M-50-63H50" width={7} />
      </>
    ),
  },
  drone: {
    w: 136, h: 82, hang: true,
    art: (
      <>
        <Stroke d="M-46-52-18-40M46-52 18-40M-46-52V-66M46-52V-66" width={7} />
        <Stroke d="M-64-70H-28M28-70H64" color={c('listen')} width={8} />
        <rect x="-28" y="-60" width="56" height="34" rx="13" fill={c('talk')} />
        <Stroke d="M-18-28-26-6M18-28 26-6M-34-5H-18M18-5H34" width={5.5} />
        <circle cx="0" cy="-26" r="12" fill={c('ink')} />
        <Dot x={0} y={-26} r={6} fill={c('listen')} />
        <Stroke d="M-14-48H14" color={c('onaccent')} width={5} />
      </>
    ),
  },
  cake: {
    w: 104, h: 104,
    art: (
      <>
        {[-22, 0, 22].map((x) => <g key={x}><Stroke d={`M${x}-74V-84`} color={c('listen')} width={6} /><path d={`M${x}-103Q${x + 9}-93 ${x}-89 ${x - 9}-93 ${x}-103Z`} fill={c('warn')} /></g>)}
        <rect x="-42" y="-72" width="84" height="66" rx="9" fill={c('words')} />
        <path d="M-42-46V-62Q-42-72-32-72H32Q42-72 42-62V-46Q34-34 25-46 17-34 8-46 0-34-8-46-17-34-25-46-34-34-42-46Z" fill={c('talk')} />
        <Stroke d="M-32-20H32" color={c('onaccent')} width={5} opacity=".8" />
        <Stroke d="M-50-3H50" width={6} />
      </>
    ),
  },
  gift: {
    w: 92, h: 100,
    art: (
      <>
        <path d="M0-74C-10-102-36-100-32-84-30-76-14-74 0-74 14-74 30-76 32-84 36-100 10-102 0-74Z" fill="none" stroke={c('warn')} strokeWidth="8" />
        <rect x="-40" y="-56" width="80" height="56" rx="6" fill={c('speak')} />
        <rect x="-46" y="-74" width="92" height="24" rx="5" fill={c('speak')} />
        <path d="M-40-50H40V-44H-40Z" fill={DARK} opacity=".25" />
        <rect x="-8" y="-74" width="16" height="74" fill={c('warn')} />
      </>
    ),
  },
  dog: {
    w: 96, h: 112,
    art: (
      <>
        <Stroke d="M26-14Q46-14 42-36" color={c('words')} width={10} />
        <path d="M-24-58H20Q34-34 32 0H-26Q-30-34-24-58Z" fill={c('words')} />
        <Stroke d="M-10-4V-22M14-4V-22" color={DARK} width={4} opacity=".3" />
        <rect x="-32" y="-108" width="60" height="56" rx="24" fill={c('words')} />
        <path d="M-26-104Q-46-104-44-72-40-62-28-74ZM22-104Q42-104 40-72 36-62 24-74Z" fill={HAIR.brown} />
        <rect x="-18" y="-82" width="32" height="24" rx="12" fill={c('panel')} />
        <ellipse cx="-2" cy="-77" rx="6" ry="4.5" fill={c('ink')} />
        <Stroke d="M-9-67Q-2-61 5-67" width={3} />
        <Dot x={-16} y={-88} r={3.6} fill={DARK} /><Dot x={12} y={-88} r={3.6} fill={DARK} />
        <Stroke d="M-20-49H16" color={c('listen')} width={8} />
      </>
    ),
  },
  book: {
    w: 116, h: 82,
    art: (
      <>
        <path d="M-58-72H58V0H-58Z" fill={c('listen')} stroke={c('listen')} strokeWidth="0" />
        <path d="M0-70Q-20-84-50-80V-10Q-20-14 0-4 20-14 50-10V-80Q20-84 0-70Z" fill={c('panel')} />
        <Stroke d="M0-68V-8" color={c('line')} width={4} />
        <Stroke d="M-38-62Q-24-63-12-58M-38-46Q-24-47-12-42M-38-30Q-24-31-12-26M12-58Q24-63 38-62M12-42Q24-47 38-46" color={c('soft')} width={5} />
      </>
    ),
  },
  medicine: {
    w: 98, h: 100,
    art: (
      <>
        <rect x="-38" y="-98" width="46" height="20" rx="5" fill={c('ink')} />
        <rect x="-44" y="-80" width="58" height="80" rx="10" fill={c('words')} />
        <rect x="-44" y="-60" width="58" height="42" fill={c('panel')} />
        <Stroke d="M-15-51V-27M-27-39H-3" color={c('bad')} width={8} />
        <g transform="translate(30 -14) rotate(-28)"><rect x="-22" y="-11" width="44" height="22" rx="11" fill={c('panel')} /><path d="M0-11H11A11 11 0 0 1 11 11H0Z" fill={c('talk')} /></g>
      </>
    ),
  },
  dumbbell: {
    w: 124, h: 62,
    art: (
      <>
        <Stroke d="M-58-31H58" color={c('soft')} width={9} />
        <rect x="-52" y="-50" width="14" height="38" rx="5" fill={c('talk')} /><rect x="38" y="-50" width="14" height="38" rx="5" fill={c('talk')} />
        <rect x="-40" y="-62" width="18" height="62" rx="6" fill={c('ink')} /><rect x="22" y="-62" width="18" height="62" rx="6" fill={c('ink')} />
      </>
    ),
  },
  beach: {
    w: 124, h: 116,
    art: (
      <>
        <Dot x={38} y={-88} r={18} fill={c('warn')} />
        <path d="M-60 0Q-50-26 0-26T60 0Z" fill={c('warn')} />
        <path d="M-60 0Q-50-26 0-26T60 0Z" fill={c('panel')} opacity=".35" />
        <Stroke d="M-4-20Q4-50-10-78" color={HAIR.brown} width={9} />
        <path d="M-10-80Q-34-104-56-74-32-84-10-78ZM-10-80Q-20-112-46-106-22-98-10-78ZM-10-80Q0-114 26-102 2-98-10-78ZM-10-80Q18-94 30-64 10-80-10-78Z" fill={c('good')} stroke={c('good')} strokeWidth="5" strokeLinejoin="round" />
      </>
    ),
  },
  tent: {
    w: 128, h: 92,
    art: (
      <>
        <path d="M-4-84 58-4H-58Z" fill={c('words')} stroke={c('words')} strokeWidth="8" strokeLinejoin="round" />
        <path d="M-4-84 58-4H22Z" fill={DARK} opacity=".22" />
        <path d="M-14-62-34 0H12Z" fill={c('ink')} />
        <path d="M-14-62-34 0H-46Z" fill={c('panel')} />
        <Stroke d="M-4-84-10-92M-4-84 2-92" width={5} />
      </>
    ),
  },
  television: {
    w: 124, h: 100,
    art: (
      <>
        <Stroke d="M-26-3-18-20M26-3 18-20" width={7} />
        <rect x="-62" y="-100" width="124" height="82" rx="9" fill={c('ink')} />
        <rect x="-53" y="-91" width="106" height="64" rx="4" fill={c('listen')} />
        <path d="M-12-76V-42L18-59Z" fill={c('onaccent')} stroke={c('onaccent')} strokeWidth="6" strokeLinejoin="round" />
      </>
    ),
  },
  gamepad: {
    w: 120, h: 78, hang: true,
    art: (
      <>
        <path d="M-32-70H32Q48-70 53-50L60-20Q62-2 48-2 38-2 26-20H-26Q-38-2-48-2-62-2-60-20L-53-50Q-48-70-32-70Z" fill={c('grammar')} />
        <Stroke d="M-30-56V-36M-40-46H-20" color={c('onaccent')} width={7.5} />
        <Dot x={26} y={-39} r={5.5} fill={c('onaccent')} /><Dot x={38} y={-52} r={5.5} fill={c('onaccent')} />
      </>
    ),
  },
  tools: {
    w: 102, h: 102, hang: true,
    art: (
      <>
        <g transform="translate(0 -50) rotate(45)">
          <rect x="-7" y="-10" width="14" height="60" rx="6" fill={c('words')} />
          <rect x="-4" y="-40" width="8" height="34" fill={c('soft')} />
          <rect x="-7" y="-54" width="14" height="16" rx="3" fill={c('soft')} />
        </g>
        <g transform="translate(0 -50) rotate(-45)">
          <path d="M-7-26V46Q-7 54 0 54T7 46V-26Q20-34 15-50L6-40H-6L-15-50Q-20-34-7-26Z" fill={c('listen')} />
          <Dot x={0} y={44} r={4} fill={c('onaccent')} />
        </g>
      </>
    ),
  },
  key: {
    w: 118, h: 56, hang: true,
    art: (
      <>
        <Stroke d="M-8-28H54V-8M36-28V-12" color={c('warn')} width={11} />
        <circle cx="-32" cy="-28" r="20" fill="none" stroke={c('warn')} strokeWidth="13" />
      </>
    ),
  },
  train: {
    w: 88, h: 114,
    art: (
      <>
        <Stroke d="M-26-14-40-2M26-14 40-2M-32-6H32" width={6} />
        <path d="M-40-90Q-40-112-18-112H18Q40-112 40-90V-28Q40-14 26-14H-26Q-40-14-40-28Z" fill={c('speak')} />
        <rect x="-30" y="-90" width="60" height="34" rx="6" fill={c('panel')} />
        <Stroke d="M0-90V-56" color={c('speak')} width={5} />
        <Stroke d="M-12-102H12" color={c('onaccent')} width={5} />
        <Dot x={-24} y={-36} r={7} fill={c('warn')} /><Dot x={24} y={-36} r={7} fill={c('warn')} />
        <Stroke d="M-8-36H8" color={c('onaccent')} width={5} />
      </>
    ),
  },
  shirt: {
    w: 116, h: 96, hang: true,
    art: (
      <>
        <path d="M-20-92-54-74-44-46-30-52V-4H30V-52L44-46 54-74 20-92Q0-74-20-92Z" fill={c('listen')} stroke={c('listen')} strokeWidth="7" strokeLinejoin="round" />
        <Stroke d="M-26-38H26M-26-22H26" color={c('onaccent')} width={6} />
      </>
    ),
  },
  microphone: {
    w: 66, h: 114,
    art: (
      <>
        <path d="M-28-62V-54A28 28 0 0 0 28-54V-62M0-26V-4M-20-4H20" fill="none" stroke={c('ink')} strokeWidth="8" strokeLinecap="round" />
        <rect x="-18" y="-114" width="36" height="78" rx="18" fill={c('talk')} />
        <Stroke d="M-6-94H6M-6-80H6" color={c('onaccent')} width={5} />
      </>
    ),
  },
  washer: {
    w: 88, h: 106,
    art: (
      <>
        <rect x="-44" y="-104" width="88" height="100" rx="9" fill={c('panel')} />
        <path d="M-44-82V-95Q-44-104-35-104H35Q44-104 44-95V-82Z" fill={c('speak')} />
        <Stroke d="M-30-93H-14" color={c('onaccent')} width={5} /><Dot x={28} y={-93} r={5} fill={c('onaccent')} />
        <circle cx="0" cy="-44" r="27" fill={c('listen-soft')} stroke={c('ink')} strokeWidth="8" />
        <path d="M-22-42Q-11-52 0-42T22-42A22 22 0 0 1-22-42Z" fill={c('listen')} />
        <Stroke d="M-32-2H-24M24-2H32" width={5} />
      </>
    ),
  },
  sofa: {
    w: 132, h: 80,
    art: (
      <>
        <Stroke d="M-46-10V-3M46-10V-3" width={8} />
        <rect x="-50" y="-78" width="100" height="56" rx="13" fill={c('grammar')} />
        <Stroke d="M0-70V-38" color={DARK} width={4} opacity=".3" />
        <rect x="-46" y="-40" width="92" height="28" rx="6" fill={c('grammar')} /><rect x="-46" y="-40" width="92" height="28" rx="6" fill={DARK} opacity=".2" />
        <rect x="-66" y="-52" width="26" height="44" rx="11" fill={c('grammar')} /><rect x="40" y="-52" width="26" height="44" rx="11" fill={c('grammar')} />
        <rect x="-34" y="-62" width="26" height="24" rx="5" fill={c('warn')} />
      </>
    ),
  },
};

// The largest size that fits in the box; bottom center at x,y.
function Prop({ id, x, y, w, h }) {
  const prop = PROPS[id];
  if (!prop) return null;
  const s = Math.min(w / prop.w, h / prop.h, 1.45);
  return <g transform={`translate(${x} ${y - (prop.hang ? (h - prop.h * s) / 2 : 0)}) scale(${s})`}>{prop.art}</g>;
}

/* ---------- symbols, centered at 0,0 in about 30 x 30 ---------- */

export const SYMBOLS = {
  question: (k) => <><Stroke d="M-9-7C-9-19 9-19 9-7 9 1 0 0 0 7" color={k} width={5.5} /><Dot x={0} y={15} r={3.5} fill={k} /></>,
  alert: (k) => <><Stroke d="M0-15V4" color={k} width={6.5} /><Dot x={0} y={14} r={3.8} fill={k} /></>,
  check: (k) => <Check s={1.15} color={k} />,
  no: (k) => <Stroke d="M-9-9 9 9M9-9-9 9" color={k} />,
  text: (k) => <Lines rows={[[-19, -7, 38], [-19, 7, 22]]} color={k} />,
  dots: (k) => [-14, 0, 14].map((x) => <Dot key={x} x={x} y={0} r={4.5} fill={k} />),
  code: (k) => <Stroke d="M-12-9-21 0-12 9M12-9 21 0 12 9M3-12-3 12" color={k} width={4.8} />,
  idea: (k) => <><path d="M-6 6Q-12 0-12-6A12 12 0 0 1 12-6Q12 0 6 6Z" fill={k} /><Stroke d="M-4.5 12H4.5" color={k} width={4.5} /></>,
  time: (k) => <><circle r="13" fill="none" stroke={k} strokeWidth="4.5" /><Stroke d="M0-6V0L5 3" color={k} width={4} /></>,
  money: (k) => <Stroke d="M8-7Q0-13-6-9T0 0 6 9-8 7M0-16V16" color={k} width={4.5} />,
  heart: (k) => <path d="M0 13-12 1A7.5 7.5 0 0 1 0-8 7.5 7.5 0 0 1 12 1Z" fill={k} stroke={k} strokeWidth="3" strokeLinejoin="round" />,
};

/* ---------- people ---------- */

const OUTFITS = { engineer: 'hoodie', manager: 'blazer', client: 'suit', support: 'headset', waiter: 'apron', receptionist: 'badge', officer: 'cap', doctor: 'coat' };

const COAT = '#E3E9F1'; // white in both themes

const personProps = ({ role, mood, skin, hair, style, top, extra }) => ({
  skin, hair, style, mood, top: role === 'doctor' ? COAT : c(top), scarf: c(top === 'speak' ? 'grammar' : 'speak'),
  outfit: OUTFITS[role], pack: role === 'traveler' ? c('ink') : undefined,
  beard: extra === 'beard', glasses: extra === 'glasses',
});

/* ---------- layouts, drawn in 320 x 180 like the scenes of art.jsx ---------- */

const TONES = { blue: 'listen', orange: 'words', purple: 'grammar', teal: 'speak', pink: 'talk', yellow: 'warn', green: 'good', night: 'listen' };
const FURNITURE = { blue: 'ink', orange: 'words', purple: 'ink', teal: 'ink', pink: 'talk', yellow: 'ink', green: 'ink', night: 'soft' };

const OPEN = [1, 36, 58, 44, 34, 'open'];
const flip = ([side, ex, ey, wx, wy, ...rest]) => [-side, -ex, ey, -wx, wy, ...rest];
const HEAD = [1, 40, 44, 24, 10, 'open', true]; // a worried hand on the forehead

function Balloon({ symbol, x, y, w = 62, h = 44, fill, ...tail }) {
  return SYMBOLS[symbol] ? <Bubble x={x} y={y} w={w} h={h} fill={c(fill)} {...tail}><g transform={`translate(${w / 2} ${h / 2})`}>{SYMBOLS[symbol](c('onaccent'))}</g></Bubble> : null;
}

const LAYOUTS = {
  // Two people face to face at a table.
  talk({ people: [a, b], props: [main, second, third], bubble, fill, desk }) {
    return (
      <>
        <Person {...a} x={48} y={78} s={1.35} look={0.9} arms={a.mood === 'worried' ? [HEAD] : [OPEN]} />
        <Person {...b} x={272} y={78} s={1.35} look={-0.9} arms={!main || b.mood === 'talk' ? [flip(OPEN)] : []} />
        <Desk y={156} fill={desk} />
        <Prop id={main} x={170} y={158} w={second ? 88 : 104} h={bubble ? 86 : 126} />
        <Prop id={second} x={232} y={159} w={48} h={52} />
        <Prop id={third} x={104} y={159} w={42} h={42} />
        <Balloon symbol={bubble} x={92} y={8} tail={16} lean={-16} fill={fill} />
      </>
    );
  },
  // Someone presents on a board, the others watch.
  group({ people: [a, b, d, e], props: [main, second], bubble, tone, fill }) {
    const inside = tone === 'yellow' ? 'listen-soft' : 'warn-soft';
    const board = main === 'whiteboard' || main === 'dashboard';
    return (
      <>
        <rect x="82" y="10" width="160" height="122" rx="8" fill={c('panel')} />
        <rect x="90" y="18" width="144" height="106" rx="4" fill={c(inside)} />
        <Prop id={main} x={second ? 143 : 164} y={board && !second ? 108 : 104} w={second ? 82 : 116} h={second ? 78 : 82} />
        <Prop id={second} x={207} y={bubble ? 110 : 98} w={46} h={bubble ? 48 : 56} />
        <Person {...a} x={40} y={80} s={1.25} look={0.9} arms={[[1, 32, 54, 38, 24, 'point']]} />
        <Person {...b} x={282} y={80} s={1.25} look={-0.9} />
        {d && <Person {...d} x={e ? 124 : 164} y={140} s={1.15} back />}
        {e && <Person {...e} x={204} y={138} s={1.15} back />}
        <Balloon symbol={bubble} x={208} y={6} w={52} h={38} tail={38} lean={12} fill={fill} />
      </>
    );
  },
  // One person shows a big thing; a second one can look at it from the other side.
  object({ people: [a, b], props: [main, second, third], bubble, fill, desk }) {
    const standing = PROPS[main] && !PROPS[main].hang;
    return (
      <>
        {standing && <Desk y={160} fill={desk} />}
        <Prop id={main} x={b ? 178 : 208} y={standing ? 162 : 164} w={b ? 122 : 172} h={bubble ? 116 : 144} />
        {b && <Person {...b} x={280} y={80} s={1.35} look={-0.9} />}
        {a && <Person {...a} x={56} y={78} s={1.35} look={0.9} arms={[[1, 37, 56, 52, 32, a.mood === 'worried' ? 'open' : 'point']]} />}
        <Prop id={second} x={b ? 230 : 288} y={standing ? 163 : 174} w={54} h={58} />
        <Prop id={third} x={b ? 122 : 130} y={standing ? 163 : 174} w={46} h={48} />
        <Balloon symbol={bubble} x={98} y={8} w={60} h={42} tail={16} lean={-18} fill={fill} />
      </>
    );
  },
  // A video call: one tile for each person and one for what they share.
  call({ people, props: [main, second], bubble, tone, fill }) {
    const soft = ['listen-soft', 'words-soft', 'speak-soft', 'talk-soft'].filter((s) => s !== `${TONES[tone]}-soft`);
    const cells = people.map((p) => ({ p }));
    if (PROPS[main]) cells.splice(1, 0, { prop: main });
    const grid = cells.length > 3;
    const across = grid ? 2 : cells.length;
    const w = (258 - (across - 1) * 7) / across;
    const h = grid ? 50 : 104;
    return (
      <>
        <rect x="22" y="22" width="276" height="146" rx="12" fill={c('ink')} />
        {cells.map(({ p, prop }, i) => (
          <Tile key={i} x={31 + (i % across) * (w + 7)} y={31 + Math.floor(i / across) * (h + 6)} w={w} h={h} fill={prop ? c('warn-soft') : c(soft[i % soft.length])}>
            {prop ? <Prop id={prop} x={w / 2} y={h - (grid ? 4 : 14)} w={w - 16} h={grid ? 42 : 76} />
              : <Person {...p} x={w / 2} y={grid ? 28 : 54} s={grid ? 0.88 : across === 3 ? 1.12 : 1.25} look={i % across === 0 ? 0.7 : -0.7} />}
          </Tile>
        ))}
        {[['panel', 136], ['panel', 160], ['bad', 184]].map(([color, x]) => <Dot key={x} x={x} y={grid ? 153 : 152} r={7} fill={c(color)} />)}
        <Prop id={second} x={284} y={176} w={58} h={64} />
        <Balloon symbol={bubble} x={across === 3 ? 92 : 132} y={4} w={58} h={48} tail={16} lean={-14} fill={fill} />
      </>
    );
  },
  // At the computer, alone or with someone beside.
  desk({ people: [a, b], props, bubble, fill, desk }) {
    const [main, second, third] = props.filter((p) => p !== 'laptop'); // there is always one on the desk
    return (
      <>
        <Prop id={main} x={b ? 50 : 72} y={158} w={b ? 84 : 116} h={bubble || b ? 112 : 134} />
        <Person {...a} x={b ? 140 : 218} y={80} s={1.35} look={b ? 0.8 : -0.6} arms={a.mood === 'worried' ? [HEAD] : []} />
        {b && <Person {...b} x={260} y={82} s={1.35} look={-0.8} />}
        <Desk y={156} fill={desk} />
        <Laptop x={b ? 200 : 208} y={158} w={88} fill={c(a.top === c('speak') || b?.top === c('speak') ? 'grammar' : 'speak')} mark={c('onaccent')} />
        <Prop id={second} x={292} y={159} w={48} h={54} />
        <Prop id={third} x={b ? 118 : 138} y={159} w={40} h={44} />
        <Balloon symbol={bubble} x={b ? 172 : 124} y={8} w={62} h={44} tail={b ? 16 : 50} lean={b ? -14 : 14} fill={fill} />
      </>
    );
  },
  // A hotel, a shop, an airport: someone works behind the counter, the first person is the visitor.
  counter({ people: [a, b, d], props: [main, second, third], bubble, fill, desk, tone }) {
    return (
      <>
        <Prop id={main} x={264} y={130} w={100} h={bubble ? 104 : 116} />
        <Person {...b} x={d ? 178 : 166} y={72} s={1.3} look={-0.9} />
        <Desk y={128} fill={desk} />
        <rect x="-400" y="140" width="1120" height="500" fill={c('panel')} opacity={tone === 'pink' || tone === 'orange' ? 0.25 : 0.14} />
        <Prop id={second} x={216} y={136} w={44} h={48} />
        {!d && <Prop id={third} x={132} y={136} w={38} h={40} />}
        {d && <Person {...d} x={24} y={104} s={1.35} back />}
        <Person {...a} x={d ? 94 : 66} y={112} s={1.5} back />
        <Balloon symbol={bubble} x={d ? 92 : 78} y={6} w={58} h={42} tail={42} lean={20} fill={fill} />
      </>
    );
  },
  // People together at a table: a dinner, a workshop, a break.
  table({ people, props: [main, second, third], bubble, fill, desk }) {
    const xs = { 2: [62, 258], 3: [52, 160, 268], 4: [36, 118, 202, 284] }[people.length] || [];
    const two = people.length === 2;
    return (
      <>
        {(two ? [168] : bubble ? [214] : [106, 214]).map((x) => (
          <g key={x}>
            <Stroke d={`M${x}-400V14`} color={c('soft')} width={3} />
            <path d={`M${x - 20} 30Q${x - 18} 10 ${x} 10T${x + 20} 30Z`} fill={c('warn')} />
          </g>
        ))}
        {people.map((p, i) => <Person key={i} {...p} x={xs[i]} y={i % 2 && !two ? 74 : 80} s={people.length === 4 ? 1.12 : 1.28} look={i < people.length / 2 ? 0.8 : -0.8} arms={i === 0 && p.mood === 'talk' && people.length < 4 ? [OPEN] : []} />)}
        <Desk y={152} fill={desk} />
        <Prop id={main} x={160} y={155} w={two ? 108 : 84} h={two ? 96 : 52} />
        <Prop id={second} x={two ? 238 : 214} y={155} w={50} h={44} />
        <Prop id={third} x={two ? 84 : 106} y={155} w={50} h={44} />
        <Balloon symbol={bubble} x={two ? 86 : people.length === 4 ? 54 : 78} y={6} w={54} h={40} tail={14} lean={-14} fill={fill} />
      </>
    );
  },
};

const Night = () => (
  <>
    <rect x="-400" y="-400" width="1120" height="980" fill={DARK} />
    <Dot x={292} y={26} r={13} fill={HAIR.gray} />
    <Dot x={286} y={22} r={11.5} fill={DARK} />
    {[[14, 26], [112, 14], [204, 12], [246, 34], [308, 62], [84, 40]].map(([x, y]) => <Dot key={x} x={x} y={y} r={2.2} fill={HAIR.gray} />)}
  </>
);

/** The picture of a lesson: the one made for it, or the scene of a handwritten lesson. */
export default function LessonPicture({ lesson, whole, className = '' }) {
  const picture = lesson.picture;
  const layout = LAYOUTS[picture?.layout];
  if (!layout) return <Scene id={lesson.id} whole={whole} className={className} />;
  const night = picture.tone === 'night';
  const tone = TONES[picture.tone] ? picture.tone : 'blue';
  const people = picture.people.map(personProps);
  // The bubble has a color that is not the clothes of the one who speaks.
  const fill = ['grammar', 'listen', 'speak', 'talk'].find((k) => k !== TONES[tone] && people.every((p) => p.top !== c(k))) || (tone === 'purple' ? 'listen' : 'grammar');
  return (
    // At night everything uses its dark theme colors.
    <svg viewBox="0 0 320 180" preserveAspectRatio={whole ? 'xMidYMax meet' : 'xMidYMid slice'} className={className} style={night ? { colorScheme: 'dark' } : undefined} aria-hidden="true" focusable="false">
      {night ? <Night /> : <rect x="-400" y="-400" width="1120" height="980" fill={c(`${TONES[tone]}-soft`)} />}
      {layout({ people, props: picture.props, bubble: picture.bubble, tone, fill, desk: night ? HAIR.brown : c(FURNITURE[tone]) })}
    </svg>
  );
}

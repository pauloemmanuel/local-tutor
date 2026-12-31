import { useId } from 'react';

// Every picture is inline SVG. Colors come from the CSS variables in index.css, so the
// light and dark themes both work. Skin and hair are the only fixed tones.
export const c = (name) => `var(--c-${name})`;
export const SKIN = { deep: '#7A4930', brown: '#9A5F3C', tan: '#C98D5E', light: '#EDBB94' };
export const DARK = '#1B2036'; // faces, shade and the night sky
export const HAIR = { black: '#363B59', brown: '#50301F', red: '#A8502A', gray: '#A9AFBC' };

/* ---------- shared pieces ---------- */

// `side` puts the thumb toward the head.
function Hand({ x, y, angle, pose, skin, side }) {
  return (
    <g transform={`translate(${x} ${y}) rotate(${angle}) scale(${side} 1)`} stroke={skin} strokeLinecap="round" fill="none">
      <rect x="-5.5" y="-7" width="11" height="13" rx="5" fill={skin} stroke="none" />
      {pose === 'open' && <path d="M-4-5-6-12M-1.3-6-2-14.5M1.5-6 2-14.5M4-5 6-12M-3 3-9.5-2" strokeWidth="3.3" />}
      {pose === 'point' && <path d="M-2.5-4V-17" strokeWidth="4.4" />}
      {pose === 'cup' && <path d="M-2.5-3V-12M1.5-3V-14M4 0 8-6" strokeWidth="5" />}
    </g>
  );
}

// An arm is [side, elbowX, elbowY, wristX, wristY, pose, shadow]; side -1 is the left of the
// picture. The shadow keeps a hand visible in front of a face of the same color.
function Arm({ arm, top, skin }) {
  const [side, ex, ey, wx, wy, pose = 'fist', shadow] = arm;
  const len = Math.hypot(wx - ex, wy - ey) || 1;
  const ux = (wx - ex) / len;
  const uy = (wy - ey) / len;
  const d = `M${side * 20} 35L${ex} ${ey}L${wx} ${wy}`;
  const hand = { x: wx + ux * 9, y: wy + uy * 9, angle: (Math.atan2(ux, -uy) * 180) / Math.PI, pose, side };
  const line = { d, fill: 'none', strokeWidth: 13, strokeLinecap: 'round', strokeLinejoin: 'round' };
  return (
    <g>
      {shadow && <g opacity=".35"><Hand {...hand} x={hand.x - side * 1.5} y={hand.y + 2.5} skin={DARK} /></g>}
      {pose !== 'none' && <Hand {...hand} skin={skin} />}
      <path {...line} stroke={top} />
      <path {...line} stroke={DARK} opacity=".16" />
    </g>
  );
}

const CAP = 'M-15.5 1C-19-15-10-23 1-22.5 13-23 19-14 15.5 1 14-6 11-9.5 5-10-3-9-12-10-15.5 1Z';
const SIDE_PART = 'M-15.5 2C-19-15-9-24 3-22.5 15-22 18-12 15.5 2 14-3 13-7 10-11 3-6-8-5-13-6Z';

function HairBack({ style, color }) {
  if (style === 'bob') return <path d="M-19 14V-4C-19-30 19-30 19-4V14Q19 19 14 19H-14Q-19 19-19 14Z" fill={color} />;
  if (style === 'long') return <path d="M-19-4C-19-30 19-30 19-4L22 34Q22 40 16 40H-16Q-22 40-22 34Z" fill={color} />;
  if (style === 'bun') return <circle cx="0" cy="-26" r="9" fill={color} />;
  if (style === 'curly')
    return (
      <g fill={color}>
        {[[-15, 5, 8], [-18, -7, 9], [-12, -19, 9], [0, -23, 10], [12, -19, 9], [18, -7, 9], [15, 5, 8]].map(([x, y, r]) => (
          <circle key={x} cx={x} cy={y} r={r} />
        ))}
      </g>
    );
  return null;
}

function Mouth({ mood }) {
  if (mood === 'talk') return <ellipse cx="0" cy="9" rx="3.6" ry="3" fill={DARK} />;
  const d = { smile: 'M-5 7.5Q0 12.5 5 7.5', flat: 'M-4 9.5H4', worried: 'M-4.5 11Q0 6.5 4.5 11' }[mood];
  return <path d={d} fill="none" stroke={DARK} strokeWidth="2" strokeLinecap="round" />;
}

// What tells the job of a person: only drawn from the front.
function Outfit({ id }) {
  if (id === 'suit')
    return (
      <>
        <path d="M-13 23 0 62 13 23 7 21Q0 29-7 21Z" fill={c('panel')} />
        <path d="M-3.5 28H3.5L2.5 33 5 50 0 57-5 50-2.5 33Z" fill={c('ink')} />
      </>
    );
  if (id === 'blazer') return <path d="M-13 23 0 56 13 23 7 21Q0 29-7 21Z" fill={c('panel')} />;
  if (id === 'hoodie') return <path d="M-14 25Q0 40 14 25M-6 33V46M6 33V46" fill="none" stroke={DARK} strokeOpacity=".4" strokeWidth="3.4" strokeLinecap="round" />;
  if (id === 'apron') return <path d="M-14 24V46M14 24V46M-18 48H18V160H-18Z" fill={c('panel')} stroke={c('panel')} strokeWidth="5" strokeLinejoin="round" />;
  if (id === 'coat')
    return (
      <>
        <path d="M-12 23 0 60 12 23 7 21Q0 29-7 21Z" fill={c('speak')} />
        <path d="M-13 24C-15 40-12 48-4 50M13 24C15 40 12 48 4 50" fill="none" stroke={DARK} strokeWidth="3" strokeLinecap="round" />
        <circle cx="4" cy="52" r="5" fill={DARK} />
      </>
    );
  if (id === 'badge')
    return (
      <>
        <path d="M-11 24 0 46 11 24" fill="none" stroke={c('panel')} strokeWidth="3" />
        <rect x="-7" y="44" width="14" height="17" rx="3" fill={c('panel')} />
        <circle cx="0" cy="50.5" r="3" fill={c('ink')} />
      </>
    );
  return null;
}

// Head center is 0,0. The body runs far down, so the frame or a desk always cuts it.
export function Person({ x, y, s = 1.2, skin = 'tan', hair = 'black', style = 'short', top = c('listen'), look = 0, mood = 'smile', beard, glasses, back, pack, scarf, outfit, arms = [] }) {
  const tone = SKIN[skin];
  const hairTone = HAIR[hair];
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      {pack && <rect x="-33" y="27" width="66" height="62" rx="14" fill={pack} />}
      {style !== 'hijab' && <HairBack style={style} color={hairTone} />}
      <path d="M-28 160V46Q-28 25-8 23H8Q28 25 28 46V160Z" fill={top} />
      {pack && <path d="M-15 24V70M15 24V70" stroke={pack} strokeWidth="6" />}
      <path d="M-7 8H7V22Q0 31-7 22Z" fill={tone} />
      <path d="M-7 15Q0 21 7 15V18Q0 24-7 18Z" fill={DARK} opacity=".2" />
      {!back && <Outfit id={outfit} />}
      {style === 'hijab' && <path d="M-19 0C-19-29 19-29 19 0 19 12 17 20 22 28 12 38-12 38-22 28-17 20-19 12-19 0Z" fill={scarf} />}
      {back ? (
        <>
          {style === 'short' && <path d="M-15-2a4 4 0 0 0 0 8M15-2a4 4 0 0 1 0 8" fill={tone} stroke={tone} strokeWidth="3" />}
          <path d="M-16.5-2C-17.5-28 17.5-28 16.5-2 16.5 7 14 12 11 15Q0 18-11 15C-14 12-16.5 7-16.5-2Z" fill={hairTone} />
        </>
      ) : (
        <>
          {style !== 'hijab' && <path d="M-18 2a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0-9 0M9 2a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0-9 0" fill={tone} />}
          <rect x="-14" y={style === 'hijab' ? -14 : -18} width="28" height={style === 'hijab' ? 32 : 36} rx="14" fill={tone} />
          {beard && <path d="M-14.5-1C-15 14-9 21 0 21S15 14 14.5-1C12 4 9 4.5 5 4H-5C-9 4.5-12 4-14.5-1Z" fill={hairTone} />}
          {beard && <rect x={-6 + look * 3} y="5.5" width="12" height="7" rx="3.5" fill={tone} />}
          <g transform={`translate(${look * 3.5} 0)`}>
            <circle cx="-5.5" cy="-1" r="1.9" fill={DARK} />
            <circle cx="5.5" cy="-1" r="1.9" fill={DARK} />
            {mood === 'worried' && <path d="M-9-5.5-4-7.5M9-5.5 4-7.5" stroke={DARK} strokeWidth="1.8" strokeLinecap="round" />}
            {glasses && <path d="M-10.5-1a5 5 0 1 0 10 0a5 5 0 1 0-10 0M.5-1a5 5 0 1 0 10 0a5 5 0 1 0-10 0" fill="none" stroke={DARK} strokeWidth="1.6" />}
            <Mouth mood={mood} />
          </g>
          {['short', 'bun', 'bob'].includes(style) && <path d={CAP} fill={hairTone} />}
          {['long', 'side'].includes(style) && <path d={SIDE_PART} fill={hairTone} />}
          {style === 'curly' && <path d="M-15.5 1C-21-28 21-28 15.5 1 13-8 7-11 0-11S-13-8-15.5 1Z" fill={hairTone} />}
        </>
      )}
      {outfit === 'cap' && !back && <path d="M-17-8C-20-30 20-30 17-8L21-5Q0-12-21-5Z" fill={c('ink')} />}
      {outfit === 'cap' && !back && <circle cx="0" cy="-17" r="3.6" fill={c('warn')} />}
      {outfit === 'headset' && !back && (
        <g fill="none" stroke={c('ink')} strokeLinecap="round">
          <path d="M-18 0C-20-31 20-31 18 0" strokeWidth="4" />
          <path d="M-18-2V6M18-2V6" strokeWidth="8" />
          <path d="M-18 8Q-17 18-7 16" strokeWidth="3" />
        </g>
      )}
      {arms.map((arm, i) => <Arm key={i} arm={arm} top={top} skin={tone} />)}
    </g>
  );
}

// Seen from behind, standing on the desk at x,y (bottom center).
export function Laptop({ x, y, w = 92, fill = c('ink'), mark = c('panel') }) {
  const h = w * 0.6;
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x={-w / 2} y={-h} width={w} height={h} rx="7" fill={fill} />
      <circle cx="0" cy={-h / 2} r={w * 0.07} fill={mark} />
      <rect x={-w / 2 - 9} y="-5" width={w + 18} height="7" rx="3.5" fill={c('soft')} />
    </g>
  );
}

// x,y is the top left corner. The tail leaves the bottom edge at `tail` and leans toward `lean`.
export function Bubble({ x, y, w, h, tail = 20, lean = 0, fill = c('panel'), children }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d={`M${tail - 8} ${h - 2}H${tail + 8}L${tail + lean} ${h + 14}Z`} fill={fill} stroke={fill} strokeWidth="2" strokeLinejoin="round" />
      <rect width={w} height={h} rx={Math.min(14, h / 2)} fill={fill} />
      {children}
    </g>
  );
}

export const Lines = ({ rows, color, width = 5 }) => (
  <g stroke={color} strokeWidth={width} strokeLinecap="round">
    {rows.map(([x, y, len]) => <path key={`${x} ${y}`} d={`M${x} ${y}h${len}`} />)}
  </g>
);

export const Stroke = ({ d, color = c('ink'), width = 6, ...rest }) => (
  <path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" {...rest} />
);

export const Desk = ({ y = 150, fill = c('ink') }) => <rect x="-400" y={y} width="1120" height="60" fill={fill} />;

// A nested svg cuts what is outside it, with no clip ids to keep unique.
export const Tile = ({ x, y, w, h, fill, children }) => (
  <svg x={x} y={y} width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
    <rect width={w} height={h} fill={fill} />
    {children}
  </svg>
);

/* ---------- scenes, all drawn in 320 x 180 ---------- */

const SCENES = {
  intro: {
    bg: 'listen-soft',
    art: (
      <>
        <rect x="24" y="16" width="104" height="170" rx="4" fill={c('listen')} />
        <rect x="34" y="26" width="84" height="160" fill={c('line')} />
        <Person x={76} y={80} s={1.3} skin="brown" style="curly" top={c('words')} pack={c('ink')} look={0.8} arms={[[1, 40, 44, 42, 14, 'open']]} />
        <Person x={246} y={66} s={1.15} skin="light" hair="red" style="side" top={c('grammar')} look={-0.8} beard />
        <Person x={196} y={88} s={1.2} skin="tan" style="long" top={c('speak')} look={-0.8} arms={[[-1, -36, 46, -34, 18, 'open']]} />
        <Person x={290} y={90} s={1.2} skin="deep" top={c('talk')} look={-0.8} glasses />
      </>
    ),
  },
  standup: {
    bg: 'words-soft',
    art: (
      <>
        <rect x="84" y="12" width="152" height="116" rx="8" fill={c('panel')} />
        <Stroke d="M134.5 24V116M185.5 24V116" color={c('line')} width={3} />
        {[[94, 24, 'listen'], [94, 50, 'talk'], [94, 76, 'words'], [145, 24, 'grammar'], [145, 50, 'speak'], [196, 24, 'speak']].map(([x, y, color]) => (
          <rect key={`${x}${y}`} x={x} y={y} width="30" height="20" rx="4" fill={c(color)} />
        ))}
        <Person x={44} y={80} s={1.25} skin="deep" style="bun" top={c('listen')} look={0.9} mood="talk" arms={[[1, 34, 50, 47, 14, 'point']]} />
        <Person x={278} y={78} s={1.25} skin="light" hair="brown" style="short" top={c('speak')} look={-0.9} beard />
        <Person x={122} y={138} s={1.15} back hair="gray" top={c('grammar')} />
        <Person x={204} y={134} s={1.15} back skin="light" hair="red" style="bob" top={c('talk')} />
      </>
    ),
  },
  clarify: {
    bg: 'grammar-soft',
    art: (
      <>
        <rect x="22" y="24" width="276" height="142" rx="12" fill={c('ink')} />
        <Tile x={31} y={33} w={125} h={104} fill={c('listen-soft')}>
          <Person x={54} y={56} s={1.2} skin="tan" hair="brown" style="side" top={c('listen')} look={0.6} mood="talk" />
        </Tile>
        <Tile x={164} y={33} w={125} h={104} fill={c('words-soft')}>
          <Person x={72} y={56} s={1.2} skin="deep" style="hijab" scarf={c('speak')} top={c('words')} look={-0.7} />
        </Tile>
        <circle cx="136" cy="151" r="7" fill={c('panel')} />
        <circle cx="160" cy="151" r="7" fill={c('panel')} />
        <circle cx="184" cy="151" r="7" fill={c('bad')} />
        <Bubble x={122} y={10} w={68} h={66} tail={18} lean={-16} fill={c('grammar')}>
          <Stroke d="M24 25C24 11 45 11 45 25 45 34 34 33 34 42" color={c('onaccent')} width={7} />
          <circle cx="34" cy="53.5" r="4.5" fill={c('onaccent')} />
        </Bubble>
      </>
    ),
  },
  delay: {
    bg: 'warn-soft',
    art: (
      <>
        <rect x="118" y="26" width="178" height="138" rx="10" fill={c('panel')} />
        <path d="M118 54V36Q118 26 128 26H286Q296 26 296 36V54Z" fill={c('bad')} />
        <Stroke d="M152 16V36M262 16V36" width={8} />
        {[0, 1, 2].map((r) => [0, 1, 2, 3, 4].map((k) => (
          <rect key={`${r}${k}`} x={128 + k * 32.5} y={64 + r * 32} width="26" height="25" rx="4" fill={c('sunken')} />
        )))}
        <rect x="160.5" y="64" width="26" height="25" rx="4" fill={c('bad-soft')} />
        <Stroke d="M166 69 181 84M181 69 166 84" color={c('bad')} width={5} />
        <rect x="255" y="125" width="32" height="31" rx="5" fill={c('good')} />
        <Stroke d="M263 141 269 147 280 134" color={c('onaccent')} width={5} />
        <Stroke d="M196 76H238Q270 76 270 104V112" width={7} />
        <Stroke d="M259 104 270 116 281 104" width={7} />
        <Person x={62} y={76} s={1.35} skin="light" hair="brown" style="bob" top={c('listen')} look={0.8} mood="flat" arms={[[1, 38, 56, 57, 28, 'point']]} />
      </>
    ),
  },
  design: {
    bg: 'speak-soft',
    art: (
      <>
        <Stroke d="M54 130 44 190M196 130 206 190" color={c('soft')} width={7} />
        <rect x="18" y="12" width="210" height="130" rx="8" fill={c('panel')} />
        <rect x="32" y="56" width="46" height="38" rx="6" fill={c('listen')} />
        <rect x="108" y="24" width="50" height="34" rx="6" fill={c('grammar')} />
        <rect x="108" y="94" width="50" height="34" rx="6" fill={c('talk')} />
        <path d="M182 70V94A16 7 0 0 0 214 94V70Z" fill={c('words')} />
        <ellipse cx="198" cy="70" rx="16" ry="7" fill={c('words')} stroke={c('panel')} strokeWidth="2.5" />
        <Stroke d="M82 68 100 50M91 48 101 48.5 101 58M82 84 100 102M91 104 101 103.5 101 94" width={4.5} />
        <Stroke d="M163 41H198V55M190 48 198 56 206 48M163 112H190" width={4.5} />
        <Stroke d="M194 113 214 126" color={c('talk')} width={7} />
        <Person x={270} y={78} s={1.35} skin="brown" top={c('speak')} look={-0.9} beard glasses arms={[[-1, -34, 62, -44, 43]]} />
      </>
    ),
  },
  review: {
    bg: 'grammar-soft',
    art: (
      <>
        <rect x="18" y="16" width="196" height="150" rx="10" fill={c('panel')} />
        <path d="M18 38V26Q18 16 28 16H204Q214 16 214 26V38Z" fill={c('ink')} />
        {[32, 44, 56].map((x) => <circle key={x} cx={x} cy="27" r="3.5" fill={c('panel')} />)}
        <rect x="18" y="66" width="196" height="24" fill={c('bad-soft')} />
        <rect x="18" y="90" width="196" height="48" fill={c('good-soft')} />
        <Stroke d="M28 78H38" color={c('bad')} width={5} />
        <Stroke d="M28 102H38M33 97V107M28 126H38M33 121V131" color={c('good')} width={5} />
        <Lines rows={[[52, 53, 50], [116, 53, 30], [52, 152, 70]]} color={c('soft')} width={6} />
        <Lines rows={[[52, 78, 84]]} color={c('bad')} width={6} />
        <Lines rows={[[52, 102, 36], [102, 102, 40], [62, 126, 62]]} color={c('good')} width={6} />
        <Person x={264} y={114} s={1.35} skin="deep" style="curly" top={c('words')} look={-0.8} />
        <Bubble x={172} y={12} w={122} h={44} tail={76} lean={6} fill={c('grammar')}>
          <Lines rows={[[16, 16, 84], [16, 29, 52]]} color={c('onaccent')} width={6} />
        </Bubble>
        <Bubble x={150} y={112} w={62} h={36} tail={18} lean={-14} fill={c('listen')}>
          <Stroke d="M21 18 28 25 41 11" color={c('onaccent')} width={5.5} />
        </Bubble>
      </>
    ),
  },
  disagree: {
    bg: 'talk-soft',
    art: (
      <>
        <Bubble x={88} y={14} w={74} h={56} tail={16} lean={-14} fill={c('listen')}>
          <rect x="24" y="15" width="26" height="26" rx="4" fill={c('onaccent')} />
        </Bubble>
        <Bubble x={158} y={52} w={74} h={56} tail={58} lean={14} fill={c('words')}>
          <circle cx="37" cy="28" r="14" fill={c('onaccent')} />
        </Bubble>
        <Person x={50} y={88} s={1.35} skin="brown" hair="black" style="long" top={c('listen')} look={0.9} mood="talk" arms={[[1, 36, 62, 50, 40, 'open']]} />
        <Person x={272} y={88} s={1.35} skin="light" hair="gray" top={c('words')} look={-0.9} mood="flat" glasses arms={[[-1, -34, 66, -22, 50]]} />
      </>
    ),
  },
  incident: {
    bg: null,
    art: (
      <>
        <rect x="-400" y="-400" width="1120" height="980" fill={DARK} />
        <circle cx="282" cy="34" r="15" fill={HAIR.gray} />
        <circle cx="275" cy="29" r="13" fill={DARK} />
        {[[180, 22], [214, 44], [242, 18], [300, 72], [20, 28]].map(([x, y]) => <circle key={x} cx={x} cy={y} r="2.2" fill={HAIR.gray} />)}
        <rect x="44" y="70" width="104" height="120" rx="7" fill={HAIR.gray} />
        {[78, 104, 130].map((y, i) => (
          <g key={y}>
            <rect x="52" y={y} width="88" height="21" rx="3" fill={i === 0 ? c('bad') : DARK} />
            <Lines rows={[[62, y + 10.5, 28]]} color={i === 0 ? c('onaccent') : HAIR.gray} />
            <circle cx="128" cy={y + 10.5} r="4" fill={i === 0 ? c('onaccent') : HAIR.gray} />
          </g>
        ))}
        <path d="M96 14 126 62H66Z" fill={c('bad')} stroke={c('bad')} strokeWidth="8" strokeLinejoin="round" />
        <Stroke d="M96 28V43" color={c('onaccent')} width={7} />
        <circle cx="96" cy="55" r="4" fill={c('onaccent')} />
        <Stroke d="M50 26 40 18M44 44H31M142 26 152 18M148 44H161" color={c('bad')} width={5} />
        <Person x={238} y={82} s={1.3} skin="tan" style="side" top={c('listen')} look={-0.8} mood="worried" arms={[[1, 40, 44, 24, 10, 'open', true]]} />
        <Desk y={156} fill={HAIR.brown} />
        <Laptop x={226} y={158} w={84} fill={HAIR.gray} mark={DARK} />
      </>
    ),
  },
  postmortem: {
    bg: 'listen-soft',
    art: (
      <>
        <rect x="112" y="18" width="192" height="146" rx="10" fill={c('panel')} />
        <Lines rows={[[128, 38, 44], [128, 58, 26], [246, 38, 40], [246, 58, 26], [246, 126, 40], [246, 146, 22], [246, 82, 40], [246, 102, 30]]} color={c('line')} width={7} />
        <Stroke d="M166 128 146 148" color={c('words')} width={13} />
        <circle cx="194" cy="92" r="38" fill={c('bad-soft')} stroke={c('words')} strokeWidth="9" />
        <circle cx="194" cy="92" r="21" fill={c('bad')} />
        <Stroke d="M194 81V92" color={c('onaccent')} width={6} />
        <circle cx="194" cy="102" r="3.5" fill={c('onaccent')} />
        <Person x={58} y={74} s={1.35} skin="deep" hair="gray" style="short" top={c('grammar')} look={0.9} mood="flat" glasses arms={[[1, 36, 66, 56, 58]]} />
      </>
    ),
  },
  mentor: {
    bg: 'speak-soft',
    art: (
      <>
        <Person x={92} y={86} s={1.4} skin="light" hair="gray" style="bun" top={c('grammar')} look={0.8} glasses mood="talk" />
        <Person x={228} y={90} s={1.4} skin="brown" style="short" top={c('words')} look={-0.8} />
        <Desk y={156} />
        <Laptop x={160} y={158} w={92} fill={c('speak')} mark={c('onaccent')} />
        <Bubble x={124} y={12} w={84} h={46} tail={18} lean={-12}>
          <Stroke d="M26 14 16 23 26 32M58 14 68 23 58 32M46 12 38 34" color={c('speak')} width={5} />
        </Bubble>
      </>
    ),
  },
  interview: {
    bg: 'talk-soft',
    art: (
      <>
        <rect x="142" y="130" width="36" height="30" fill={c('soft')} />
        <Desk y={156} fill={c('talk')} />
        <rect x="56" y="12" width="208" height="126" rx="10" fill={c('ink')} />
        <Tile x={64} y={20} w={192} h={110} fill={c('listen-soft')}>
          <Person x={110} y={52} s={1.35} skin="tan" style="long" top={c('listen')} look={-0.5} mood="talk" />
        </Tile>
        <Tile x={210} y={26} w={40} h={34} fill={c('words-soft')}>
          <Person x={20} y={17} s={0.6} skin="deep" top={c('words')} />
        </Tile>
        <Person x={78} y={122} s={1.5} back skin="deep" top={c('words')} />
        <g transform="translate(236 104) rotate(6)">
          <rect width="58" height="70" rx="5" fill={c('panel')} stroke={c('talk')} strokeWidth="3" />
          <circle cx="17" cy="18" r="8" fill={c('words')} />
          <Lines rows={[[33, 14, 14], [33, 24, 10], [12, 38, 34], [12, 49, 34], [12, 60, 20]]} color={c('soft')} width={4.5} />
        </g>
      </>
    ),
  },
  negotiate: {
    bg: 'good-soft',
    art: (
      <>
        <rect x="127" y="12" width="66" height="78" rx="6" fill={c('panel')} />
        <Lines rows={[[139, 27, 42], [139, 39, 42], [139, 51, 26]]} color={c('soft')} />
        <Stroke d="M138 74C144 62 148 62 146 72S154 66 158 72" color={c('listen')} width={3.5} />
        <circle cx="190" cy="84" r="15" fill={c('good')} />
        <Stroke d="M183 84 188 89 198 79" color={c('onaccent')} width={5} />
        <Person x={62} y={72} s={1.35} skin="deep" style="bob" top={c('grammar')} look={0.9} arms={[[1, 32, 66, 58, 50, 'none']]} />
        <Person x={258} y={72} s={1.35} skin="light" hair="red" top={c('listen')} look={-0.9} beard arms={[[-1, -32, 66, -58, 50, 'none']]} />
        <path d="M144 134 164 128Q176 126 174 136 171 143 161 144L148 147Z" fill={SKIN.deep} />
        <path d="M176 134 158 125Q149 122 146 129 145 133 152 135L160 138 172 147Z" fill={SKIN.light} />
        <Desk y={166} />
      </>
    ),
  },
  personal: {
    bg: 'words-soft',
    art: (
      <>
        <Bubble x={92} y={18} w={82} h={42} tail={18} lean={-14} fill={c('speak')}>
          <Lines rows={[[16, 15, 50], [16, 28, 32]]} color={c('onaccent')} />
        </Bubble>
        <Bubble x={172} y={56} w={58} h={38} tail={42} lean={14} fill={c('panel')}>
          {[17, 29, 41].map((x) => <circle key={x} cx={x} cy="19" r="4.5" fill={c('ink')} />)}
        </Bubble>
        <Person x={62} y={84} s={1.35} skin="brown" top={c('listen')} look={0.9} mood="talk" arms={[[1, 34, 58, 46, 38, 'open']]} />
        <Person x={264} y={86} s={1.35} skin="tan" hair="red" style="bob" top={c('grammar')} look={-0.9} />
        <Desk y={156} />
        {[[132, 'talk'], [194, 'speak']].map(([x, color]) => (
          <g key={x}>
            <path d={`M${x + 20} 139h5a5 5 0 0 1 0 10h-5`} fill="none" stroke={c(color)} strokeWidth="4" />
            <path d={`M${x} 134H${x + 22}V148Q${x + 22} 156 ${x + 14} 156H${x + 8}Q${x} 156 ${x} 148Z`} fill={c(color)} />
          </g>
        ))}
      </>
    ),
  },
};

/** `whole`: nothing is cut, and the background fills what is left. */
export function Scene({ id, whole, className = '' }) {
  const scene = SCENES[id] || SCENES.personal;
  return (
    <svg viewBox="0 0 320 180" preserveAspectRatio={whole ? 'xMidYMax meet' : 'xMidYMid slice'} className={className} aria-hidden="true" focusable="false">
      {scene.bg && <rect x="-400" y="-400" width="1120" height="980" fill={c(scene.bg)} />}
      {scene.art}
    </svg>
  );
}

/* ---------- teacher ---------- */

const TEACHER_CSS = `
.art-t { transform-box: fill-box; transform-origin: center; }
@media (prefers-reduced-motion: no-preference) {
  .art-mouth { animation: art-mouth .42s ease-in-out infinite alternate; }
  .art-nod { animation: art-nod 1.6s ease-in-out infinite alternate; }
  .art-wave { animation: art-wave 1.5s ease-in-out infinite; }
}
@keyframes art-mouth { from { transform: scaleY(.45); } to { transform: scaleY(1); } }
@keyframes art-nod { from { transform: translateY(-2px); } to { transform: translateY(4px); } }
@keyframes art-wave { 0%, 100% { opacity: .25; } 50% { opacity: 1; } }
`;

// She has her own tones: the lesson people are simpler. White stays white in both themes (eyes, teeth, shirt cuffs).
const HER = { skin: SKIN.brown, shade: '#774527', lip: '#6B2A20', hair: '#2A2D45', shine: '#4C5277', metal: '#C3C9D6', white: '#FFFFFF' };

// Drawn in 400 x 400, the head around 200,150. A hand is [x, y, angle, pose, size], after the sleeve `d`.
const TEACHER = {
  idle: { tilt: 0, brow: 0, mouth: 'smile' },
  listening: { tilt: 5, brow: -3, mouth: 'soft', sleeve: 'M66 430 66 330 106 240', hand: [111, 228, 16, 'cup', 1.12] },
  speaking: { tilt: -2, brow: -3, mouth: 'talk', sleeve: 'M306 440 334 366 318 312', hand: [315, 301, 16, 'open', 1.12] },
  thinking: { tilt: -5, brow: -2, mouth: 'think', look: [5, -5], sleeve: 'M344 440 336 376 280 292', hand: [272, 281, -33, 'point', 1.12] },
  stopping: { tilt: 3, brow: -6, mouth: 'soft', sleeve: 'M322 440 326 390 302 334', hand: [299, 322, -6, 'open', 1.42] },
  happy: { tilt: -4, brow: -5, mouth: 'laugh', sleeve: 'M312 440 338 340 326 262', hand: [324, 250, 8, 'open', 1.12] },
};

function TeacherHand({ x, y, angle, pose, size, side, shadow }) {
  const skin = shadow ? DARK : HER.skin;
  const crease = { stroke: shadow ? DARK : HER.shade, strokeWidth: 3 };
  return (
    <g transform={`translate(${x} ${y}) rotate(${angle}) scale(${side * size} ${size})`} fill="none" stroke={skin} strokeLinecap="round" strokeLinejoin="round">
      <path d="M-13 16V0C-20-10-21-24-18-36H18C21-22 18-8 13 0V16Z" fill={skin} stroke="none" />
      {pose === 'open' && (
        <>
          <path d="M-13-34-19-60M-4.5-36-6-70M5-36 7-69M13.5-34 20-57" strokeWidth="10.5" />
          <path d="M-12-8Q-24-14-33-32" strokeWidth="11.5" />
          <path d="M-9-10Q-6-22 6-24" {...crease} />
        </>
      )}
      {pose === 'cup' && (
        <>
          <path d="M-12-34-14-56M-3-36-3-64M6-36 8-62M14-32 17-52" strokeWidth="11" />
          <path d="M-7.5-40-8.5-56M2-40 2.5-60M10.5-38 12.5-54" {...crease} />
        </>
      )}
      {pose === 'point' && (
        <>
          <path d="M-10-32-12-66" strokeWidth="11.5" />
          <rect x="-17" y="-43" width="37" height="27" rx="11" fill={skin} stroke="none" />
          <path d="M-3-39V-25M8-38V-25M-17-30V-40" {...crease} />
          <path d="M-14-13Q-4-20 7-16" strokeWidth="10.5" />
        </>
      )}
    </g>
  );
}

function TeacherFace({ brow, mouth, look: [lx, ly] = [0, 0] }) {
  return (
    <>
      <path d="M148 140C148 82 252 82 252 140V164C252 200 224 224 200 224S148 200 148 164Z" fill={HER.skin} />
      {[[178, -1], [222, 1]].map(([x, out]) => (
        <g key={x}>
          {mouth === 'laugh' ? <Stroke d={`M${x - 12} 160Q${x} 146 ${x + 12} 160`} color={DARK} width={5} /> : (
            <>
              <path d={`M${x - 12} 159Q${x} 143 ${x + 12} 159 ${x} 169 ${x - 12} 159Z`} fill={HER.white} />
              <circle cx={x + lx} cy={157 + ly * 0.6} r="6.6" fill={DARK} />
              <circle cx={x + lx + 2} cy={154.5 + ly * 0.6} r="1.9" fill={HER.white} />
              <Stroke d={`M${x - 13} 158Q${x} 142 ${x + 13} 158`} color={DARK} width={4.2} />
            </>
          )}
          <Stroke d={`M${x - out * 13} ${138 + brow}Q${x + out * 2} ${128 + brow} ${x + out * 16} ${137 + brow}`} color={HER.hair} width={5.5} />
        </g>
      ))}
      <Stroke d="M200 164 195 180Q199 184 205 182" color={HER.shade} width={4} />
      {mouth === 'smile' && <path d="M179 194Q200 202 221 194 214 212 200 212T179 194Z" fill={HER.white} stroke={HER.lip} strokeWidth="4.5" strokeLinejoin="round" />}
      {mouth === 'soft' && <Stroke d="M183 198Q200 210 217 198" color={HER.lip} width={5.5} />}
      {mouth === 'think' && <Stroke d="M188 202Q201 203 213 197" color={HER.lip} width={5.5} />}
      {mouth === 'talk' && (
        <g className="art-t art-mouth">
          <path d="M184 194Q200 189 216 194 215 214 200 214T184 194Z" fill={DARK} stroke={HER.lip} strokeWidth="4" strokeLinejoin="round" />
          <path d="M189 195Q200 192 211 195V199H189Z" fill={HER.white} />
        </g>
      )}
      {mouth === 'laugh' && (
        <>
          <path d="M177 192H223Q220 216 200 216T177 192Z" fill={DARK} stroke={HER.lip} strokeWidth="4" strokeLinejoin="round" />
          <path d="M181 194H219L216 201H184Z" fill={HER.white} />
        </>
      )}
    </>
  );
}

/** The teacher without the disc, in 400 x 400. The body goes on down to y 600, for a desk or a frame to cut. */
export function TeacherFigure({ mood = 'idle', sleeve, hand, children }) {
  const pose = TEACHER[mood];
  const head = `rotate(${pose.tilt} 200 220) translate(200 250) scale(1.1) translate(-200 -250)`;
  const top = c('grammar');
  const lapels = 'M170 248 144 296 166 302 158 316 200 384 200 366 176 262ZM230 248 256 296 234 302 242 316 200 384 200 366 224 262Z';
  const arm = { d: sleeve || pose.sleeve, fill: 'none', strokeLinejoin: 'round' };
  const [x, y, angle, kind, size] = hand || pose.hand || [];
  const nod = mood === 'listening' || mood === 'speaking' ? 'art-t art-nod' : undefined;
  return (
    <>
      <g transform={head}>
        <path className={nod} d="M206 34C232 24 262 38 268 58 292 62 306 88 298 110 316 126 316 154 302 168 314 186 308 214 290 222 290 244 266 258 246 246H154C136 260 108 246 108 224 90 214 86 188 98 172 84 154 86 128 102 114 94 88 110 64 134 60 144 34 180 24 206 34Z" fill={HER.hair} />
      </g>
      <path d="M56 600V350C60 292 104 276 152 260L176 246H224L248 260C296 276 340 292 344 350V600Z" fill={top} />
      <path d="M168 252 200 372 232 252Z" fill={c('panel')} />
      <path d="M176 206H224V250Q224 276 200 280 176 276 176 250Z" fill={HER.skin} />
      <path d="M176 218Q200 246 224 218V232Q200 256 176 232Z" fill={HER.shade} />
      <path d={lapels} fill={top} />
      <path d={lapels} fill={DARK} opacity=".25" />
      <Stroke d="M200 384V600" color={DARK} width={4} opacity=".25" />
      <g transform={head}>
        <g className={nod}>
          <TeacherFace {...pose} />
          <path d="M143 182C146 158 142 146 150 138 148 124 158 118 166 116 170 104 180 100 184 88 192 100 206 98 214 106 228 104 238 114 240 126 252 134 256 152 257 182 276 150 276 96 240 68 210 48 160 54 140 88 126 116 130 154 143 182Z" fill={HER.hair} />
          <Stroke d="M222 52Q246 50 256 70M282 94Q296 108 288 122M118 96Q124 82 138 80M104 146Q102 162 112 170M290 184Q292 198 282 206M118 208Q124 222 138 222" color={HER.shine} width={5} />
          <path d="M146 150C134 26 266 26 254 150" fill="none" stroke={HER.metal} strokeWidth="6.5" />
          <rect x="246" y="140" width="15" height="36" rx="7.5" fill={DARK} />
          <Stroke d="M143 176Q144 211 172 211" color={DARK} width={4.5} />
          <rect x="164" y="205" width="19" height="12" rx="6" fill={DARK} />
          <rect x="131" y="136" width="24" height="44" rx="12" fill={DARK} />
          <rect x="138" y="146" width="10" height="24" rx="5" fill="#FF9A57" />
        </g>
      </g>
      {children}
      {arm.d && (
        <>
          {mood !== 'happy' && mood !== 'speaking' && <g opacity=".3"><TeacherHand shadow x={x + 3} y={y + 5} angle={angle} pose={kind} size={size} side={x < 200 ? -1 : 1} /></g>}
          <TeacherHand x={x} y={y} angle={angle} pose={kind} size={size} side={x < 200 ? -1 : 1} />
          <path {...arm} stroke={top} strokeWidth="48" />
          <path {...arm} stroke={DARK} strokeWidth="48" opacity=".16" />
        </>
      )}
    </>
  );
}

export function Teacher({ mood = 'idle', className = '' }) {
  const key = TEACHER[mood] ? mood : 'idle';
  const disc = useId().replace(/\W/g, '');
  return (
    <svg viewBox="0 0 400 400" className={className} aria-hidden="true" focusable="false">
      <style>{TEACHER_CSS}</style>
      <clipPath id={disc}><circle cx="200" cy="200" r="196" /></clipPath>
      <circle cx="200" cy="200" r="196" fill={c('speak-soft')} />
      <circle cx="200" cy="200" r="196" fill={c('speak')} opacity=".3" />
      <g clipPath={`url(#${disc})`}><g transform="translate(-20 -12) scale(1.1)"><TeacherFigure mood={key} /></g></g>
      {key === 'listening' && (
        <g>
          <Stroke className="art-wave" d="M336 164Q352 184 336 204" color={c('listen')} width={10} />
          <Stroke className="art-wave" style={{ animationDelay: '-.4s' }} d="M358 146Q386 184 358 222" color={c('listen')} width={10} />
        </g>
      )}
      {key === 'speaking' && (
        <Bubble x={300} y={22} w={94} h={62} tail={24} lean={-14} fill={c('talk')}>
          {[25, 47, 69].map((x, i) => (
            <circle key={x} className="art-wave" style={{ animationDelay: `${i * 0.25}s` }} cx={x} cy="31" r="7.5" fill={c('onaccent')} />
          ))}
        </Bubble>
      )}
      {key === 'thinking' && (
        <g fill={c('talk')}>
          <circle cx="322" cy="98" r="8" />
          <circle cx="342" cy="70" r="13" />
          <circle cx="368" cy="34" r="20" />
        </g>
      )}
      {key === 'stopping' && <Stroke className="art-wave" d="M364 232 382 218M374 270H396" color={c('talk')} width={10} />}
    </svg>
  );
}

import { Bubble, DARK, HAIR, Laptop, Lines, Stroke, TeacherFigure, c } from './art';
import { PROPS } from './picture';

const TALK = [18, 34, 52, 30, 62, 44, 24, 50, 36, 20, 42, 26];

/**
 * The teacher in a live lesson, 1200 x 630, for the README and for sharing. Not used by the app.
 * The left side, 0 to 490, is empty for a title: pass it as children, in SVG.
 */
export default function TeacherPromo({ children, className = '' }) {
  return (
    <svg viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg" className={className} role="img" aria-label="An English teacher with a headset in a live lesson">
      <rect width="1200" height="630" fill={c('speak-soft')} />
      <circle cx="765" cy="330" r="285" fill={c('speak')} opacity=".3" />
      {/* The lesson on the wall */}
      <rect x="972" y="70" width="196" height="242" rx="18" fill={c('panel')} />
      <path d="M972 108V88Q972 70 990 70H1150Q1168 70 1168 88V108Z" fill={c('ink')} />
      {[992, 1010, 1028].map((x) => <circle key={x} cx={x} cy="89" r="5.5" fill={c('panel')} />)}
      <Lines rows={[[998, 138, 142], [998, 164, 92]]} color={c('soft')} width={9} />
      <rect x="990" y="194" width="160" height="38" rx="8" fill={c('bad-soft')} />
      <Stroke d="M1008 213H1112" color={c('bad')} width={9} />
      <rect x="990" y="246" width="160" height="38" rx="8" fill={c('good-soft')} />
      <Stroke d="M1008 265H1092M1114 265 1121 272 1134 257" color={c('good')} width={9} />
      <g transform="translate(511 74) scale(1.27)">
        <TeacherFigure mood="speaking" sleeve="M84 450 44 400 40 316" hand={[40, 304, -4, 'open', 1.15]} />
      </g>
      {/* What she says and what you say */}
      <Bubble x={506} y={84} w={126} h={82} tail={92} lean={26} fill={c('talk')}>
        {[36, 63, 90].map((x) => <circle key={x} cx={x} cy="41" r="10" fill={c('onaccent')} />)}
      </Bubble>
      <rect y="536" width="1200" height="94" fill="#10203A" />
      <Laptop x={975} y={540} w={176} fill={c('listen')} mark={c('onaccent')} />
      <g transform="translate(1138 538) scale(1.05)">{PROPS.plant.art}</g>
      {/* The microphone is open: your voice */}
      <g transform="translate(706 583)">
        {TALK.map((h, i) => <Stroke key={i} d={`M${i * 13} ${-h / 2.4}V${h / 2.4}`} color={HAIR.gray} width={6} />)}
        <circle cx="-34" cy="0" r="11" fill={c('bad')} />
      </g>
      <rect y="536" width="1200" height="7" fill={DARK} opacity=".18" />
      {children}
    </svg>
  );
}

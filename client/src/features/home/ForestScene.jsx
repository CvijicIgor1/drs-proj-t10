import forest from './forest.webp'
import { TRAIL_AXIS, TRAIL_SHAPE } from './trailPath'
import { useParallax } from './useParallax'

const VIEW_BOX = '0 0 1920 1272'
const FILL = 'absolute inset-0 size-full overflow-visible'
// 35.5% / 41.7% je mesto gde put nestaje u svetlu; oko njega se scena uvećava.
const LAYER = 'absolute inset-0 origin-[35.5%_41.7%] will-change-transform'
const RAY =
  'absolute -top-[6%] origin-[30%_0] animate-glow bg-linear-to-r from-transparent via-sun/45 to-transparent mix-blend-screen blur-[13px]'
const MIST = 'absolute animate-drift rounded-full blur-[34px]'

// Ista traka u tri načina mešanja: tako izgleda kao svetlo na zemlji, jer se
// kroz nju vide lišće i senke.
const TRAIL_LIGHT = [
  { blend: 'overlay', opacity: 0.95 },
  { blend: 'soft-light', opacity: 1 },
  { blend: 'normal', opacity: 0.13 },
]

function Trail({ blend, opacity }) {
  const id = `trail-${blend}`
  return (
    <svg viewBox={VIEW_BOX} className={FILL} style={{ mixBlendMode: blend, opacity }}>
      <defs>
        <linearGradient id={`${id}-color`} gradientUnits="userSpaceOnUse" x1="0" y1="1250" x2="0" y2="540">
          <stop offset="0" stopColor="#ffd27a" stopOpacity="0.8" />
          <stop offset="0.55" stopColor="#ffdb8c" />
          <stop offset="0.85" stopColor="#ffe9b0" />
          <stop offset="1" stopColor="#fff3c4" stopOpacity="0.25" />
        </linearGradient>
        <filter id={`${id}-blur`} x="-20%" y="-5%" width="140%" height="110%">
          <feGaussianBlur stdDeviation="3.2" />
        </filter>
        <mask id={`${id}-mask`} maskUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1400">
          <path
            className="animate-draw"
            pathLength="1"
            d={TRAIL_AXIS}
            fill="none"
            stroke="#fff"
            strokeWidth="80"
            strokeDasharray="1 1.2"
          />
        </mask>
      </defs>
      <g mask={`url(#${id}-mask)`}>
        <path d={TRAIL_SHAPE} fill={`url(#${id}-color)`} filter={`url(#${id}-blur)`} />
      </g>
    </svg>
  )
}

function Flag() {
  return (
    <svg viewBox={VIEW_BOX} className={FILL}>
      <defs>
        <linearGradient id="flag-cloth" x1="0" x2="1" y1="0" y2="0.15">
          <stop offset="0" stopColor="#b87a1e" />
          <stop offset="0.28" stopColor="#e8b04a" />
          <stop offset="0.52" stopColor="#c4872a" />
          <stop offset="0.78" stopColor="#edbb5c" />
          <stop offset="1" stopColor="#cf9435" />
        </linearGradient>
        <linearGradient id="flag-pole">
          <stop offset="0" stopColor="#d9c58c" />
          <stop offset="0.45" stopColor="#6b5232" />
          <stop offset="1" stopColor="#3b2c1a" />
        </linearGradient>
        <filter id="flag-soft" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="0.7" />
        </filter>
        <filter id="flag-shadow" x="-50%" y="-200%" width="200%" height="500%">
          <feGaussianBlur stdDeviation="3" />
        </filter>
      </defs>
      <g className="origin-[30%_100%] animate-flag [transform-box:fill-box]">
        <path d="M742 584L716 618" stroke="#1a2410" strokeOpacity="0.5" strokeWidth="5" filter="url(#flag-shadow)" />
        <g filter="url(#flag-soft)">
          <path d="M739.5 586L740.5 486L744.5 486L744.5 586Z" fill="url(#flag-pole)" />
          <path
            className="origin-left animate-wave [transform-box:fill-box]"
            d="M744 489C756 485 764 495 776 492C784 490 790 495 797 500C788 504 782 510 772 509C762 508 754 517 744 515Z"
            fill="url(#flag-cloth)"
          />
          <path d="M733 588Q737 576 736 570Q740 578 741 588ZM740 589Q743 577 748 572Q746 581 748 589Z" fill="#5e7a2c" />
        </g>
      </g>
    </svg>
  )
}

function FrontTree() {
  return (
    <svg viewBox={VIEW_BOX} className={FILL}>
      <defs>
        <filter id="tree-soft" x="-5%" y="-5%" width="110%" height="110%">
          <feGaussianBlur stdDeviation="2.2" />
        </filter>
        <mask id="tree-mask" maskUnits="userSpaceOnUse" x="1100" y="-20" width="700" height="1320">
          <path
            filter="url(#tree-soft)"
            fill="#fff"
            d="M1281 -20 1284 300 1291 640 1292 880 1278 962 1232 1010 1262 1050 1296 1092 1330 1128 1392 1172 1470 1196 1540 1232 1590 1300 1680 1300 1640 1222 1560 1170 1512 1092 1480 1000 1462 860 1446 640 1428 380 1418 -20Z"
          />
        </mask>
      </defs>
      <image href={forest} width="1920" height="1272" mask="url(#tree-mask)" />
    </svg>
  )
}

/**
 * Fotografija šume podeljena u slojeve: put sa stazom i zastavicom, zraci i
 * magla, stablo napred i lišće uz kameru. Popunjava roditelja, koji mora imati
 * position: relative.
 */
export function ForestScene() {
  const sceneRef = useParallax()

  return (
    <div ref={sceneRef} className="absolute inset-0 overflow-hidden bg-forest" aria-hidden="true">
      <div className="absolute top-[66%] left-[56%] aspect-[1920/1272] w-[104%] min-w-[max(1500px,240vh)] -translate-x-[35.5%] -translate-y-[41.7%] animate-dawn lg:top-[44%] lg:left-1/2 lg:min-w-[max(1120px,165vh)] lg:-translate-x-1/2">
        <div className={LAYER} data-depth="0.16" data-mouse="5" data-zoom="0.06">
          <img src={forest} alt="" className="block size-full object-cover" fetchPriority="high" />
          {TRAIL_LIGHT.map((light) => (
            <Trail key={light.blend} {...light} />
          ))}
          <Flag />
        </div>
        <div className={LAYER} data-depth="0.1" data-mouse="-4" data-zoom="0.1">
          <div className={`${RAY} left-[33%] h-[105%] w-[13%] -rotate-24`} />
          <div className={`${RAY} left-[36%] h-[115%] w-[9%] -rotate-38 [animation-duration:8s]`} />
          <div className={`${RAY} left-[30%] h-[95%] w-[8%] -rotate-9 [animation-duration:10s]`} />
          <div className={`${MIST} top-[36%] left-[12%] h-[17%] w-[62%] bg-mist/42`} />
          <div
            className={`${MIST} top-1/2 left-[38%] h-[13%] w-[52%] bg-mist/30 [animation-direction:alternate-reverse] [animation-duration:22s]`}
          />
        </div>
        <div className={LAYER} data-depth="0" data-mouse="-13" data-zoom="0.2">
          <FrontTree />
        </div>
        <div className={LAYER} data-depth="-0.12" data-mouse="-26" data-zoom="0.34">
          <div className="absolute -top-[12%] -left-[9%] h-[46%] w-1/2 overflow-hidden mask-[radial-gradient(ellipse_at_12%_8%,#000_34%,transparent_68%)] blur-[9px]">
            <img
              src={forest}
              alt=""
              className="absolute -top-[4%] -left-[74%] w-[300%] max-w-none brightness-62 saturate-110"
            />
          </div>
        </div>
      </div>
      {/* Zatamnjenje ispod navigacije i naslova, da beli tekst bude čitljiv. */}
      <div className="absolute inset-0 bg-linear-to-b from-scrim/86 via-scrim/55 via-42% to-transparent to-62% lg:from-scrim/62 lg:via-transparent lg:via-22%" />
      <div className="absolute inset-0 hidden bg-linear-to-l from-scrim/78 from-8% via-scrim/50 via-38% to-transparent to-62% lg:block" />
    </div>
  )
}

export function TeamBadge({ team, size = 'h-11 w-11 text-sm' }) {
  return (
    <span className={`grid shrink-0 place-items-center rounded-full border-2 font-bold ${size}`}
      style={{ borderColor: team.color, color: team.color }}>
      {team.short}
    </span>
  )
}

export function BallChip({ ball }) {
  const label = ball.is_wicket ? 'W'
    : ball.extra_type ? `${ball.runs ?? ball.total_runs}${{ wide: 'wd', noball: 'nb', bye: 'b', legbye: 'lb' }[ball.extra_type]}`
      : String(ball.runs ?? ball.total_runs)
  const tone = ball.is_wicket ? 'bg-rose-500 text-white'
    : !ball.extra_type && (label === '4' || label === '6') ? 'bg-volt text-night' : 'bg-line'
  return <span className={`grid h-9 min-w-9 place-items-center rounded-full px-1.5 text-sm font-bold ${tone}`}>{label}</span>
}

export default function Scoreboard({ board }) {
  const teams = Object.fromEntries(board.match.teams.map((t) => [t.name, t]))
  const live = board.innings[board.innings.length - 1]
  const first = board.innings.length > 1 ? board.innings[0] : null
  return (
    <section className="card">
      <div className="flex items-center justify-between gap-2 text-xs text-muted">
        <span>{board.match.title} · {board.match.venue}</span>
        <span>Innings {live.number} · {board.match.overs} overs</span>
      </div>
      <div className="mt-3 flex items-center gap-3">
        <TeamBadge team={teams[live.batting_team]} />
        <div className="min-w-0">
          <p className="font-semibold leading-tight">{live.batting_team} <span className="text-xs text-volt">batting</span></p>
          <p className="text-4xl font-extrabold">
            {live.runs}/{live.wickets} <span className="text-base font-medium text-muted">({live.overs} ov)</span>
          </p>
        </div>
        <div className="ml-auto text-right">
          <TeamBadge team={teams[live.bowling_team]} size="ml-auto h-9 w-9 text-xs" />
          <p className="mt-1 text-xs text-muted">{live.bowling_team} bowling</p>
        </div>
      </div>
      <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-sm">
        <div><dt className="inline text-muted">Run rate </dt><dd className="inline font-semibold">{live.run_rate.toFixed(2)}</dd></div>
        {live.target && <div><dt className="inline text-muted">Target </dt><dd className="inline font-semibold">{live.target}</dd></div>}
        {live.required && <div><dt className="inline text-muted">Required rate </dt><dd className="inline font-semibold">{live.required.rate?.toFixed(2) ?? '–'}</dd></div>}
      </dl>
      {live.required && <p className="mt-1 text-sm text-volt">Need {live.required.runs} from {live.required.balls} balls</p>}
      {first && <p className="mt-1 text-sm text-muted">{first.batting_team} {first.runs}/{first.wickets} ({first.overs})</p>}
      {board.match.result && <p className="mt-2 font-semibold text-volt">{board.match.result}</p>}
      <div className="mt-4 flex items-center gap-2 overflow-x-auto">
        <span className="text-xs text-muted">Last 6</span>
        {board.last_six.map((ball) => <BallChip key={ball.seq} ball={ball} />)}
      </div>
    </section>
  )
}

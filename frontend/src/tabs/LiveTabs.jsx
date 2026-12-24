import { BallChip } from '../components/Scoreboard'

export function Table({ head, rows }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead><tr>{head.map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-t border-line">
              {row.cells.map((cell, i) => <td key={head[i]} className="td">{cell}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function CommentaryList({ balls }) {
  if (!balls.length) return <p className="text-muted">Waiting for the first ball…</p>
  return (
    <ol className="space-y-3">
      {balls.map((ball) => (
        <li key={ball.seq} className="flex gap-3">
          <span className="w-10 shrink-0 pt-2 text-sm text-muted">{ball.over_number - 1}.{ball.ball_number}</span>
          <BallChip ball={ball} />
          <p className="pt-1.5 text-sm">
            {ball.commentary}
            <span className={`ml-2 rounded border px-1 text-[10px] uppercase ${ball.commentary_source === 'ai' ? 'border-volt text-volt' : 'border-line text-muted'}`}
              title={ball.commentary_source === 'ai' ? 'Written by AI from this delivery' : 'Automatic text (AI not used for this ball)'}>
              {ball.commentary_source === 'ai' ? 'AI' : 'Auto'}
            </span>
          </p>
        </li>
      ))}
    </ol>
  )
}

export function LiveTab({ board, balls }) {
  const live = board.innings[board.innings.length - 1]
  const bowler = live.current_bowler
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="space-y-4">
        <section className="card">
          <Table head={['Batter', 'R', 'B', '4s', '6s', 'SR']}
            rows={live.current_batters.map((b, i) => ({
              key: b.name,
              cells: [`${b.name}${i === 0 ? ' *' : ''}`, b.runs, b.balls, b.fours, b.sixes, b.strike_rate],
            }))} />
        </section>
        <section className="card">
          {bowler ? (
            <Table head={['Bowler', 'O', 'R', 'W', 'Econ']}
              rows={[{ key: bowler.name, cells: [bowler.name, bowler.overs, bowler.runs, bowler.wickets, bowler.economy] }]} />
          ) : <p className="text-sm text-muted">The bowler appears after the first ball of the innings.</p>}
        </section>
      </div>
      <section className="card">
        <h2 className="mb-3 font-semibold">Latest</h2>
        <CommentaryList balls={balls.slice(-8).reverse()} />
      </section>
    </div>
  )
}

export function CommentaryTab({ balls }) {
  return (
    <section className="card">
      <CommentaryList balls={[...balls].reverse()} />
    </section>
  )
}

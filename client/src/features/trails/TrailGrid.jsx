import { TrailCard } from './TrailCard'

export function TrailGrid({ trails }) {
  return (
    <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(330px,100%),1fr))] gap-7">
      {trails.map((trail, index) => (
        <li
          key={trail.id}
          className="animate-enter"
          style={{ animationDelay: `${index * 80}ms` }}
        >
          <TrailCard trail={trail} />
        </li>
      ))}
    </ul>
  )
}

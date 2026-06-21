export default function Spinner({ size = 28 }) {
  return (
    <div className="flex items-center justify-center w-full py-16">
      <div className="rounded-full border-2 animate-spin"
        style={{ width: size, height: size, borderColor: '#e5e7ef', borderTopColor: '#2563eb' }} />
    </div>
  )
}

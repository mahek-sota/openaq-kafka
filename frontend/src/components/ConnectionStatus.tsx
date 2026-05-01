interface Props {
  connected: boolean;
}

export default function ConnectionStatus({ connected }: Props) {
  return (
    <div className="conn">
      <span className={`dot ${connected ? "live" : "down"}`} />
      {connected ? "Live (WebSocket)" : "Disconnected"}
    </div>
  );
}

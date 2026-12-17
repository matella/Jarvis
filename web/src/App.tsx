// App shell: one conversation channel feeding three surfaces (presence / console / insight); a
// toggle swaps the view without dropping the WebSocket or transcript. Voice (P10) drives the orb's
// audio-reactivity. Cmd-K palette + decision-inspector modal are global. Atmosphere layers here.

import { useEffect, useMemo, useRef, useState } from "react";

import { CommandPalette, useCommandPalette, type Command } from "./components/CommandPalette";
import { ConnectionSettings } from "./components/ConnectionSettings";
import { ConsoleMode } from "./components/ConsoleMode";
import { DecisionInspector } from "./components/DecisionInspector";
import { InsightMode, type InsightTab } from "./components/InsightMode";
import { LoginGate } from "./components/LoginGate";
import { PresenceMode } from "./components/PresenceMode";
import { TopBar, type Surface } from "./components/TopBar";
import { Workspace } from "./components/Workspace";
import { speak } from "./lib/speak";
import { startWakeListen, stopWakeListen } from "./lib/wakeListen";
import { useConversation } from "./lib/useConversation";
import { useVoice } from "./lib/useVoice";

export default function App() {
  // Break the voice↔conversation cycle with a ref: the mic clip is sent via the (later) socket.
  const sendAudioRef = useRef<(b64: string) => void>(() => {});
  const voice = useVoice((b64) => sendAudioRef.current(b64));
  const [wakeOn, setWakeOn] = useState(false);
  // Spoken replies: prefer server TTS audio (Piper) if it ever arrives; otherwise the browser
  // speaks the text on-device. Either way Jarvis talks when he answers.
  const { turns, presence, conn, send, sendAudio, sendWakeChunk, newConversation, awaiting } = useConversation({
    onTts: voice.playTts,
    onReply: (text, serverWillSpeak) => { if (!serverWillSpeak) speak(text); },
    onWake: () => console.info("wake word detected — listening"),
    onWakeError: () => {
      stopWakeListen();
      setWakeOn(false);
    },
  });
  useEffect(() => () => stopWakeListen(), []);
  sendAudioRef.current = sendAudio;
  // Thinking = we're waiting for a reply, or the spine reports a processing presence.
  const thinking = awaiting || presence === "thinking" || presence === "listening";

  // Deep-link: another app (e.g. the World News site) can open the console with ?ask=<question>;
  // once the socket is open we send it once, then strip the param so a refresh won't re-ask.
  const askedRef = useRef(false);
  useEffect(() => {
    if (askedRef.current || conn !== "open") return;
    const ask = new URLSearchParams(window.location.search).get("ask");
    if (ask) {
      askedRef.current = true;
      send(ask);
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, [conn, send]);

  const [surface, setSurface] = useState<Surface>("presence");
  const [insightTab, setInsightTab] = useState<InsightTab>("topology");
  const [inspecting, setInspecting] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [dismissedArtifactTurn, setDismissedArtifactTurn] = useState<string | null>(null);
  const palette = useCommandPalette();

  // Presence-mode presenter: the most recent Jarvis turn that carried an artifact (until dismissed).
  const artifactTurn = useMemo(
    () => [...turns].reverse().find((t) => t.role === "jarvis" && (t.artifacts?.length ?? 0) > 0),
    [turns],
  );
  const presenceArtifact =
    artifactTurn && artifactTurn.id !== dismissedArtifactTurn ? artifactTurn.artifacts?.[0] : undefined;

  const disabled = conn !== "open";
  const mic = { recording: voice.recording, start: voice.startMic, stop: voice.stopMic };

  const goInsight = (tab: InsightTab) => {
    setInsightTab(tab);
    setSurface("insight");
  };
  const commands = useMemo<Command[]>(
    () => [
      { id: "presence", label: "Go to Presence", hint: "orb", run: () => setSurface("presence") },
      { id: "console", label: "Go to Console", hint: "HUD", run: () => setSurface("console") },
      { id: "topology", label: "Insight · Topology graph", run: () => goInsight("topology") },
      { id: "metrics", label: "Insight · Metric charts", run: () => goInsight("metrics") },
      { id: "approvals", label: "Insight · Approvals queue", run: () => goInsight("approvals") },
      { id: "mic", label: voice.recording ? "Stop mic" : "Start mic (talk)",
        run: () => (voice.recording ? voice.stopMic() : void voice.startMic()) },
      { id: "wake", label: wakeOn ? "Stop 'Hey Jarvis' listening" : "Start 'Hey Jarvis' listening",
        run: () => {
          if (wakeOn) {
            stopWakeListen();
            setWakeOn(false);
          } else {
            void startWakeListen(sendWakeChunk)
              .then(() => setWakeOn(true))
              .catch((err) => {
                console.error("Failed to start wake listening:", err);
                setWakeOn(false);
              });
          }
        } },
      { id: "new-convo", label: "New conversation", hint: "clear", run: newConversation },
      { id: "settings", label: "Connection settings", hint: "gateway", run: () => setSettingsOpen(true) },
    ],
    [voice.recording, wakeOn], // eslint-disable-line react-hooks/exhaustive-deps
  );

  return (
    <>
      <LoginGate onOpenSettings={() => setSettingsOpen(true)}>
        <div className="atmosphere grain scanlines relative flex h-full flex-col bg-void">
          <TopBar
            presence={presence} conn={conn} surface={surface} onSurface={setSurface}
            onSettings={() => setSettingsOpen(true)}
          />
          <main className="relative min-h-0 flex-1">
            {surface === "presence" && (
              <PresenceMode
                presence={presence} onSend={send} disabled={disabled} mic={mic} thinking={thinking}
                artifact={presenceArtifact}
                onDismiss={() => setDismissedArtifactTurn(artifactTurn?.id ?? null)}
              />
            )}
            {surface === "console" && (
              <ConsoleMode
                presence={presence} turns={turns} onSend={send} disabled={disabled} mic={mic}
                thinking={thinking}
              />
            )}
            {surface === "insight" && (
              <InsightMode tab={insightTab} onTab={setInsightTab} onInspect={setInspecting} />
            )}
            {surface === "workspace" && <Workspace />}
          </main>

          <CommandPalette open={palette.open} setOpen={palette.setOpen} commands={commands} />
          {inspecting && (
            <DecisionInspector intentId={inspecting} onClose={() => setInspecting(null)} />
          )}
        </div>
      </LoginGate>
      {settingsOpen && <ConnectionSettings onClose={() => setSettingsOpen(false)} />}
    </>
  );
}

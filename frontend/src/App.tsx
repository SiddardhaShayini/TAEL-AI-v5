import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, AlertTriangle } from "lucide-react";
import { ChatView } from "@/components/ChatView";
import { DocumentsView } from "@/components/DocumentsView";
import { MemoryView } from "@/components/MemoryView";
import { ModelsView, SettingsView } from "@/components/ModelsSettingsView";
import { Sidebar } from "@/components/Sidebar";
import { isTauriRuntime, taelIpc } from "@/lib/ipc";
import type {
  AdaptiveSettings,
  ChatMessage,
  ChatSession,
  DocumentItem,
  HardwareSnapshot,
  LocalModelInfo,
  MemoryItem,
  MemorySettings,
  ModelHealth,
  ModelStatistics,
  PromptDraft,
  ViewTab,
} from "@/types/tael";

export default function App() {
  const [activeTab, setActiveTab] = useState<ViewTab>("chat");
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streamingText, setStreamingText] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [pendingDraft, setPendingDraft] = useState<PromptDraft | null>(null);
  const [useRag, setUseRag] = useState(false);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [memorySettings, setMemorySettings] = useState<MemorySettings>({
    remember_chats: true,
    remember_personal_info: false,
    remember_long_term: false,
  });
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [models, setModels] = useState<LocalModelInfo[]>([]);
  const [modelHealth, setModelHealth] = useState<ModelHealth>({
    loaded: false,
    generating: false,
    model_path: null,
    model_name: null,
  });
  const [modelBusy, setModelBusy] = useState(false);
  const [lastStats, setLastStats] = useState<ModelStatistics | null>(null);
  const [hardware, setHardware] = useState<HardwareSnapshot | null>(null);
  const [tomlConfig, setTomlConfig] = useState<Record<string, unknown> | null>(null);
  const [adaptiveSettings, setAdaptiveSettings] = useState<AdaptiveSettings>({
    adaptiveEnabled: true,
    promptEnhancementEnabled: true,
    temperature: 0.7,
    topP: 0.9,
    maxTokens: 1024,
  });

  const streamBufferRef = useRef("");
  const activeSessionRef = useRef<string | null>(null);
  activeSessionRef.current = activeSessionId;

  const refreshWorkspace = useCallback(async () => {
    if (!isTauriRuntime()) return;
    const [sessList, docsList, memSet, memList, modelList, mHealth, allCfg, hw] =
      await Promise.allSettled([
        taelIpc.listSessions(),
        taelIpc.listDocuments(),
        taelIpc.getMemorySettings(),
        taelIpc.listMemories(),
        taelIpc.listModels(),
        taelIpc.getModelHealth(),
        taelIpc.getAllSettings(),
        taelIpc.getHardwareStatus(),
      ]);

    if (sessList.status === "fulfilled") setSessions(sessList.value);
    if (docsList.status === "fulfilled") setDocuments(docsList.value);
    if (memSet.status === "fulfilled") setMemorySettings(memSet.value);
    if (memList.status === "fulfilled") setMemories(memList.value);
    if (modelList.status === "fulfilled") setModels(modelList.value);
    if (mHealth.status === "fulfilled") setModelHealth(mHealth.value);
    if (allCfg.status === "fulfilled") {
      setTomlConfig(allCfg.value.config);
      const map = new Map(allCfg.value.settings.map((s) => [s.key, s.value]));
      setAdaptiveSettings((prev) => ({
        ...prev,
        adaptiveEnabled: map.get("ai.adaptive_enabled") !== "false",
        promptEnhancementEnabled: map.get("ai.prompt_enhancement_enabled") !== "false",
      }));
    }
    if (hw.status === "fulfilled") setHardware(hw.value.snapshot);
  }, []);

  useEffect(() => {
    void refreshWorkspace();
  }, [refreshWorkspace]);

  useEffect(() => {
    if (!isTauriRuntime()) return;
    let aborted = false;
    let rafPending = false;
    const unlisteners: Array<() => void> = [];

    void Promise.all([
      taelIpc.onToken((tok) => {
        streamBufferRef.current += tok;
        if (!rafPending) {
          rafPending = true;
          requestAnimationFrame(() => {
            rafPending = false;
            setStreamingText(streamBufferRef.current);
          });
        }
      }),
      taelIpc.onDone((stats) => {
        const finalReply = streamBufferRef.current;
        streamBufferRef.current = "";
        setStreamingText("");
        setIsGenerating(false);
        if (stats) setLastStats(stats);
        if (finalReply) {
          setMessages((prev) => [...prev, { role: "assistant", content: finalReply }]);
          const sid = activeSessionRef.current;
          if (sid) {
            void taelIpc.addSessionMessage(sid, "assistant", finalReply);
          }
        }
      }),
      taelIpc.onError((err) => {
        streamBufferRef.current = "";
        setStreamingText("");
        setIsGenerating(false);
        setMessages((prev) => [...prev, { role: "assistant", content: `Error: ${err}` }]);
      }),
      taelIpc.onHardware((snap) => setHardware(snap)),
    ]).then((fns) => {
      if (aborted) {
        fns.forEach((fn) => fn());
      } else {
        unlisteners.push(...fns);
      }
    });

    return () => {
      aborted = true;
      unlisteners.forEach((fn) => fn());
    };
  }, []);

  const ensureActiveSession = async (firstTitle: string): Promise<string> => {
    if (activeSessionId) return activeSessionId;
    const created = await taelIpc.createSession(firstTitle.slice(0, 48) || "New Chat");
    setActiveSessionId(created.id);
    if (!created.ephemeral) {
      setSessions((prev) => [created, ...prev]);
    }
    return created.id;
  };

  const dispatchPrompt = async (finalPrompt: string, enhanced?: string) => {
    const sid = isTauriRuntime() ? await ensureActiveSession(finalPrompt) : "preview";
    setMessages((prev) => [...prev, { role: "user", content: finalPrompt, enhanced_prompt: enhanced }]);
    if (isTauriRuntime()) {
      await taelIpc.addSessionMessage(sid, "user", finalPrompt, enhanced);
      streamBufferRef.current = "";
      setStreamingText("");
      setIsGenerating(true);
      await taelIpc.streamChat({
        prompt: finalPrompt,
        sessionId: sid,
        useRag,
        adaptiveEnabled: adaptiveSettings.adaptiveEnabled,
        temperature: adaptiveSettings.temperature,
        topP: adaptiveSettings.topP,
        maxTokens: adaptiveSettings.maxTokens,
      });
    }
  };

  const handleSubmitRawPrompt = async (raw: string) => {
    if (!isTauriRuntime()) {
      await dispatchPrompt(raw);
      return;
    }
    if (adaptiveSettings.promptEnhancementEnabled) {
      const draft = await taelIpc.enhancePrompt(raw);
      setPendingDraft(draft);
    } else {
      await dispatchPrompt(raw);
    }
  };

  const handleResolveDraft = async (action: "approve" | "edit" | "skip", edited?: string) => {
    if (!pendingDraft) return;
    const draft = pendingDraft;
    setPendingDraft(null);
    const finalPrompt = await taelIpc.resolvePrompt(draft.draft_id, action, edited);
    await dispatchPrompt(finalPrompt, action === "skip" ? undefined : finalPrompt);
  };

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setPendingDraft(null);
    setActiveTab("chat");
  };

  const handleSelectSession = async (sessionId: string) => {
    setActiveSessionId(sessionId);
    const loaded = await taelIpc.getSessionMessages(sessionId);
    setMessages(loaded);
  };

  const handleDeleteSession = async (sessionId: string) => {
    await taelIpc.deleteSession(sessionId);
    setSessions((prev) => prev.filter((s) => s.id !== sessionId));
    if (activeSessionId === sessionId) {
      handleNewChat();
    }
  };

  const handleLoadModel = async (filePath?: string) => {
    setModelBusy(true);
    try {
      const h = await taelIpc.loadModel(filePath);
      setModelHealth(h);
    } finally {
      setModelBusy(false);
    }
  };

  const handleUnloadModel = async () => {
    setModelBusy(true);
    try {
      const h = await taelIpc.unloadModel();
      setModelHealth(h);
    } finally {
      setModelBusy(false);
    }
  };

  const handleUpdateAdaptive = (next: AdaptiveSettings) => {
    setAdaptiveSettings(next);
    if (isTauriRuntime()) {
      void taelIpc.setSetting("ai.adaptive_enabled", String(next.adaptiveEnabled));
      void taelIpc.setSetting("ai.prompt_enhancement_enabled", String(next.promptEnhancementEnabled));
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background text-foreground">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelectSession={(sid) => void handleSelectSession(sid)}
        onNewChat={handleNewChat}
        onDeleteSession={(sid) => void handleDeleteSession(sid)}
      />

      <div className="flex flex-1 flex-col overflow-hidden">
        {hardware?.warning_message && (
          <div className="flex items-center gap-2 border-b border-border bg-secondary px-4 py-2 text-xs">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{hardware.warning_message}</span>
          </div>
        )}

        <div className="flex-1 overflow-hidden">
          {activeTab === "chat" && (
            <ChatView
              messages={messages}
              streamingText={streamingText}
              isGenerating={isGenerating}
              modelHealth={modelHealth}
              promptEnhancementEnabled={adaptiveSettings.promptEnhancementEnabled}
              pendingDraft={pendingDraft}
              useRag={useRag}
              onToggleRag={setUseRag}
              onSubmitRawPrompt={(raw) => void handleSubmitRawPrompt(raw)}
              onResolveDraft={(action, edited) => void handleResolveDraft(action, edited)}
              onStopGeneration={() => {
                void taelIpc.cancelGeneration().finally(() => {
                  setIsGenerating(false);
                });
              }}
              onLoadDefaultModel={() => void handleLoadModel()}
            />
          )}

          {activeTab === "documents" && (
            <DocumentsView
              documents={documents}
              onIngestPath={async (path) => {
                await taelIpc.ingestDocument(path);
                setDocuments(await taelIpc.listDocuments());
              }}
              onDeleteDocument={async (docId) => {
                await taelIpc.deleteDocument(docId);
                setDocuments((prev) => prev.filter((d) => d.id !== docId));
              }}
              onSearchRag={(q) => taelIpc.searchRag(q)}
            />
          )}

          {activeTab === "memory" && (
            <MemoryView
              settings={memorySettings}
              memories={memories}
              onUpdateSettings={async (patch) => {
                const updated = await taelIpc.setMemorySettings(patch);
                setMemorySettings(updated);
                setMemories(await taelIpc.listMemories());
              }}
              onAddMemory={async (cat, content) => {
                const stored = await taelIpc.addMemory(cat, content);
                if (stored) setMemories(await taelIpc.listMemories());
                return stored;
              }}
              onEditMemory={async (id, content) => {
                await taelIpc.updateMemory(id, content);
                setMemories(await taelIpc.listMemories());
              }}
              onDeleteMemory={async (id) => {
                await taelIpc.deleteMemory(id);
                setMemories((prev) => prev.filter((m) => m.id !== id));
              }}
            />
          )}

          {activeTab === "models" && (
            <ModelsView
              models={models}
              modelHealth={modelHealth}
              busy={modelBusy}
              onRefreshModels={() => void taelIpc.listModels().then(setModels)}
              onLoadModel={(path) => void handleLoadModel(path)}
              onUnloadModel={() => void handleUnloadModel()}
            />
          )}

          {activeTab === "settings" && (
            <SettingsView
              settings={adaptiveSettings}
              onChange={handleUpdateAdaptive}
              tomlConfig={tomlConfig}
            />
          )}
        </div>

        <footer className="flex items-center justify-between border-t border-border px-4 py-1.5 text-[11px] text-muted-foreground">
          <div className="flex items-center gap-2">
            <Activity className="h-3.5 w-3.5" />
            <span>
              {hardware
                ? `RAM: ${hardware.process_rss_mb.toFixed(0)} MB RSS (${hardware.available_ram_mb.toFixed(
                    0
                  )} MB free) • CPU: ${hardware.cpu_percent.toFixed(0)}% • Tier: ${hardware.tier}`
                : "Offline Local Workspace"}
            </span>
          </div>
          <div className="flex items-center gap-3">
            {lastStats && <span>{lastStats.tokens_per_second.toFixed(1)} tok/s</span>}
            <span>{modelHealth.loaded ? modelHealth.model_name : "Model unloaded"}</span>
          </div>
        </footer>
      </div>
    </div>
  );
}

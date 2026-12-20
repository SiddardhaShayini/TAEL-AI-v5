import { Activity, Cpu, Database, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useBackendHealth } from "@/hooks/useBackendHealth";

export default function App() {
  const { health, dbHealth, error, checking, checkHealth } = useBackendHealth();

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-background p-6 text-foreground">
      <div className="w-full max-w-md space-y-6 rounded-lg border border-border p-8 shadow-sm">
        <div className="space-y-2 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-secondary">
            <Cpu className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">TAEL AI v5</h1>
          <p className="text-sm text-muted-foreground">
            Task-Adaptive Efficient Language AI — Phase 2 Storage Ready
          </p>
        </div>

        <div className="space-y-3 rounded-md bg-secondary/50 p-4 text-xs text-muted-foreground">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-foreground" />
            <span>Local-first &bull; Offline-capable &bull; Zero background services</span>
          </div>
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-foreground" />
            <span>SQLite + sqlite-vec (tael.db, 384-dim embeddings)</span>
          </div>
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-foreground" />
            <span>Target baseline: Windows 11, Intel i5, 8 GB RAM, CPU-only</span>
          </div>
        </div>

        <div className="space-y-3">
          <Button
            className="w-full"
            onClick={() => void checkHealth()}
            disabled={checking}
          >
            {checking ? "Checking backend & database..." : "Check Backend & Database (IPC)"}
          </Button>

          {health && (
            <div className="space-y-1 rounded-md border border-border p-3 text-xs">
              <p className="font-medium text-foreground">Backend status: {health.status}</p>
              <p className="text-muted-foreground">
                {health.app_name} v{health.version} &bull; offline_only={String(health.offline_only)}
              </p>
              {dbHealth && (
                <p className="text-muted-foreground">
                  DB ok={String(dbHealth.ok)} &bull; schema v{dbHealth.schema_version} &bull; {dbHealth.table_count} tables
                </p>
              )}
            </div>
          )}

          {error && (
            <div className="rounded-md border border-border p-3 text-xs text-muted-foreground">
              {error}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}

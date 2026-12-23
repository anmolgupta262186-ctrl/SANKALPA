import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { Archive, LayoutTemplate, Plus } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { TemplateRead } from '../../lib/platformTypes';

export function TemplateGallery() {
  const navigate = useNavigate();
  const { workspaces, refreshPlatform } = usePlatform();
  const [templates, setTemplates] = useState<TemplateRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);
  const [selected, setSelected] = useState<TemplateRead | null>(null);
  const [nameOverride, setNameOverride] = useState('');
  const [workspaceId, setWorkspaceId] = useState('');
  const [createSuggested, setCreateSuggested] = useState(false);
  const [installing, setInstalling] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.listTemplates();
      setTemplates(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    apiClient
      .listTemplates()
      .then((data) => {
        if (active) setTemplates(data);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const openInstall = (tmpl: TemplateRead) => {
    setSelected(tmpl);
    setNameOverride(tmpl.name);
    setWorkspaceId('');
    setCreateSuggested(Boolean(tmpl.suggested_workspace_name));
  };

  const handleInstall = async () => {
    if (!selected) return;
    setInstalling(true);
    setError(null);
    try {
      const created = await apiClient.instantiateTemplate(selected.id, {
        workspace_id: workspaceId || null,
        create_suggested_workspace: !workspaceId && createSuggested,
        name_override: nameOverride.trim() || null,
      });
      setSelected(null);
      await refreshPlatform();
      navigate(`/trackers/${created.id}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setInstalling(false);
    }
  };

  const handleArchive = async (tmpl: TemplateRead) => {
    setError(null);
    try {
      await apiClient.archiveTemplate(tmpl.id);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Skeleton className="h-36 w-full" />
        <Skeleton className="h-36 w-full" />
        <Skeleton className="h-36 w-full" />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {error && (
        <ErrorBanner title="Template error" message={error.message} requestId={error.requestId} />
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {templates.map((tmpl) => (
          <Card key={tmpl.id} className="flex flex-col justify-between gap-3 p-4">
            <div className="space-y-1.5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <LayoutTemplate className="text-accent-hover h-4 w-4 shrink-0" />
                  <h3 className="text-text-primary text-sm font-semibold">{tmpl.name}</h3>
                </div>
                <Badge tone={tmpl.scope === 'system_starter' ? 'accent' : 'neutral'}>
                  {tmpl.scope === 'system_starter' ? 'Starter' : 'Custom'}
                </Badge>
              </div>
              {tmpl.description && (
                <p className="text-text-secondary text-xs leading-relaxed">{tmpl.description}</p>
              )}
              {tmpl.suggested_workspace_name && (
                <p className="text-text-muted text-[11px]">
                  Suggested workspace: {tmpl.suggested_workspace_name}
                </p>
              )}
            </div>
            <div className="flex items-center justify-between gap-2 pt-1">
              <Button variant="primary" size="sm" onClick={() => openInstall(tmpl)}>
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                Install
              </Button>
              {tmpl.scope === 'user_custom' && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => void handleArchive(tmpl)}
                  aria-label={`Archive ${tmpl.name}`}
                >
                  <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              )}
            </div>
          </Card>
        ))}
      </div>

      <Modal
        isOpen={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={`Install "${selected?.name ?? ''}"`}
        maxWidthClass="max-w-md"
      >
        <div className="flex flex-col gap-3.5">
          <Input
            label="Tracker name"
            value={nameOverride}
            onChange={(e) => setNameOverride(e.target.value)}
          />
          <Select
            label="Workspace (optional)"
            value={workspaceId}
            onChange={(e) => setWorkspaceId(e.target.value)}
          >
            <option value="">Standalone / use suggested below</option>
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name}
              </option>
            ))}
          </Select>
          {!workspaceId && selected?.suggested_workspace_name && (
            <label className="flex items-center gap-2 text-xs text-text-secondary">
              <input
                type="checkbox"
                checked={createSuggested}
                onChange={(e) => setCreateSuggested(e.target.checked)}
                className="accent-accent h-4 w-4"
              />
              Create or reuse workspace &ldquo;{selected.suggested_workspace_name}&rdquo;
            </label>
          )}
          <p className="text-text-muted text-[11px]">
            Starts with scoring and ratings disabled — opt in anytime inside Tracker Settings.
          </p>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" size="sm" onClick={() => setSelected(null)}>
              Cancel
            </Button>
            <Button
              variant="primary"
              size="sm"
              isLoading={installing}
              onClick={() => void handleInstall()}
            >
              Install Tracker
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

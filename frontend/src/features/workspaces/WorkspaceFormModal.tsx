import { useState, type FormEvent } from 'react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { ALLOWED_COLOR_TOKENS, ALLOWED_ICONS, type WorkspaceRead } from '../../lib/platformTypes';

interface WorkspaceFormModalProps {
  isOpen: boolean;
  workspace?: WorkspaceRead | null;
  onClose: () => void;
  onSaved: (workspace: WorkspaceRead) => void;
}

function slugify(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80);
}

function WorkspaceFormBody({
  workspace,
  onClose,
  onSaved,
}: Omit<WorkspaceFormModalProps, 'isOpen'>) {
  const isEdit = Boolean(workspace);
  const [name, setName] = useState(workspace?.name ?? '');
  const [slug, setSlug] = useState(workspace?.slug ?? '');
  const [slugTouched, setSlugTouched] = useState(Boolean(workspace));
  const [description, setDescription] = useState(workspace?.description ?? '');
  const [icon, setIcon] = useState(workspace?.icon ?? 'folder');
  const [colorToken, setColorToken] = useState(workspace?.color_token ?? 'indigo');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    const cleanedName = name.trim();
    const cleanedSlug = slugify(slug || cleanedName);
    if (!cleanedName) {
      setError({ message: 'Workspace name is required.', requestId: null });
      return;
    }
    if (cleanedSlug.length < 2) {
      setError({ message: 'Slug must be at least 2 characters.', requestId: null });
      return;
    }
    setSaving(true);
    try {
      const saved = workspace
        ? await apiClient.updateWorkspace(workspace.id, {
            version: workspace.version,
            name: cleanedName,
            slug: cleanedSlug,
            description: description.trim() || null,
            icon,
            color_token: colorToken,
          })
        : await apiClient.createWorkspace({
            name: cleanedName,
            slug: cleanedSlug,
            description: description.trim() || null,
            icon,
            color_token: colorToken,
          });
      onSaved(saved);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-3.5" noValidate>
      {error && (
        <ErrorBanner
          title="Could not save workspace"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      <Input
        label="Workspace name"
        value={name}
        onChange={(e) => {
          const val = e.target.value;
          setName(val);
          if (!slugTouched && !isEdit) setSlug(slugify(val));
        }}
        placeholder="e.g. Learning & Work"
        required
      />

      <Input
        label="URL slug"
        value={slug}
        onChange={(e) => {
          setSlugTouched(true);
          setSlug(e.target.value.toLowerCase());
        }}
        placeholder="learning-work"
        hint="Route: /w/<slug> (reserved system routes are blocked)"
        className="font-mono"
        required
      />

      <Input
        label="Description (optional)"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="Short summary of this module"
      />

      <div className="grid grid-cols-2 gap-3">
        <Select label="Icon" value={icon} onChange={(e) => setIcon(e.target.value)}>
          {ALLOWED_ICONS.map((key) => (
            <option key={key} value={key}>
              {key}
            </option>
          ))}
        </Select>

        <Select label="Color" value={colorToken} onChange={(e) => setColorToken(e.target.value)}>
          {ALLOWED_COLOR_TOKENS.map((c) => (
            <option key={c.key} value={c.key}>
              {c.label}
            </option>
          ))}
        </Select>
      </div>

      <div className="flex justify-end gap-2 pt-2">
        <Button variant="secondary" size="sm" onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button type="submit" variant="primary" size="sm" isLoading={saving}>
          {isEdit ? 'Save Workspace' : 'Create Workspace'}
        </Button>
      </div>
    </form>
  );
}

export function WorkspaceFormModal({
  isOpen,
  workspace,
  onClose,
  onSaved,
}: WorkspaceFormModalProps) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={workspace ? 'Edit Workspace' : 'Create Workspace'}
      maxWidthClass="max-w-md"
    >
      {isOpen && (
        <WorkspaceFormBody
          key={workspace?.id ?? 'new'}
          workspace={workspace}
          onClose={onClose}
          onSaved={onSaved}
        />
      )}
    </Modal>
  );
}

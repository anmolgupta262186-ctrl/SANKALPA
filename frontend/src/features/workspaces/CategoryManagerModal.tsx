import { useState, type FormEvent } from 'react';
import { Archive, Trash2 } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { ALLOWED_COLOR_TOKENS, type CategoryRead } from '../../lib/platformTypes';

interface CategoryManagerModalProps {
  isOpen: boolean;
  workspaceId: string;
  categories: CategoryRead[];
  onClose: () => void;
  onChanged: () => void;
}

export function CategoryManagerModal({
  isOpen,
  workspaceId,
  categories,
  onClose,
  onChanged,
}: CategoryManagerModalProps) {
  const [name, setName] = useState('');
  const [parentId, setParentId] = useState<string>('');
  const [colorToken, setColorToken] = useState('slate');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const rootCategories = categories.filter((c) => !c.parent_category_id && !c.is_archived);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await apiClient.createCategory(workspaceId, {
        name: name.trim(),
        parent_category_id: parentId || null,
        color_token: colorToken,
      });
      setName('');
      setParentId('');
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleArchive = async (catId: string) => {
    setBusy(true);
    setError(null);
    try {
      await apiClient.archiveCategory(catId);
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (catId: string) => {
    setBusy(true);
    setError(null);
    try {
      await apiClient.deleteCategory(catId);
      onChanged();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Manage Categories" maxWidthClass="max-w-lg">
      <div className="flex flex-col gap-4">
        {error && (
          <ErrorBanner
            title="Category action failed"
            message={error.message}
            requestId={error.requestId}
          />
        )}

        <form
          onSubmit={(e) => void handleCreate(e)}
          className="grid grid-cols-1 gap-2.5 sm:grid-cols-3"
        >
          <Input
            label="Category name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. DSA"
            required
          />
          <Select
            label="Parent (optional)"
            value={parentId}
            onChange={(e) => setParentId(e.target.value)}
          >
            <option value="">Top-level category</option>
            {rootCategories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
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
          <div className="sm:col-span-3 flex justify-end">
            <Button type="submit" variant="primary" size="sm" isLoading={busy}>
              Add Category
            </Button>
          </div>
        </form>

        <div className="border-border-subtle max-h-64 overflow-y-auto rounded-[var(--radius-sm)] border">
          {categories.length === 0 ? (
            <p className="text-text-muted p-4 text-center text-xs">No categories yet.</p>
          ) : (
            <ul className="divide-border-subtle divide-y">
              {categories.map((cat) => {
                const parent = categories.find((c) => c.id === cat.parent_category_id);
                return (
                  <li
                    key={cat.id}
                    className="flex items-center justify-between gap-2 px-3 py-2 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="text-text-primary truncate font-medium">
                        {parent ? `${parent.name} / ` : ''}
                        {cat.name}
                        {cat.is_archived ? ' (Archived)' : ''}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {!cat.is_archived && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => void handleArchive(cat.id)}
                          aria-label={`Archive ${cat.name}`}
                          disabled={busy}
                        >
                          <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void handleDelete(cat.id)}
                        aria-label={`Delete ${cat.name}`}
                        disabled={busy}
                      >
                        <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
        <p className="text-text-muted text-[11px]">
          Deleting a category keeps all trackers intact and clears their category link.
        </p>
      </div>
    </Modal>
  );
}

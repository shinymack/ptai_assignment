import { useEffect, useState } from "react";

const initialState = { title: "", description: "", status: "pending" };

export function TaskForm({ onSubmit, editingTask, busy }) {
  const [form, setForm] = useState(initialState);

  useEffect(() => {
    if (editingTask) {
      setForm({ title: editingTask.title, description: editingTask.description || "", status: editingTask.status });
      return;
    }
    setForm(initialState);
  }, [editingTask]);

  function handleChange(e) {
    setForm((s) => ({ ...s, [e.target.name]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    await onSubmit(form);
    if (!editingTask) setForm(initialState);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="border border-border bg-card text-card-foreground p-4 flex flex-col gap-4 shadow"
    >
      <div className="font-mono text-xs text-muted-foreground uppercase tracking-wide">
        {editingTask ? "Edit task" : "New task"}
      </div>

      <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
        Title
        <input
          className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-primary transition-colors"
          maxLength={180}
          name="title"
          onChange={handleChange}
          placeholder="Task title"
          required
          value={form.title}
        />
      </label>

      <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
        Description
        <textarea
          className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-primary transition-colors resize-none"
          maxLength={1000}
          name="description"
          onChange={handleChange}
          placeholder="Optional notes..."
          rows={3}
          value={form.description}
        />
      </label>

      <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
        Status
        <select
          className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-primary transition-colors cursor-pointer"
          name="status"
          onChange={handleChange}
          value={form.status}
        >
          <option value="pending">Pending</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
        </select>
      </label>

      <button
        className="bg-primary text-primary-foreground font-bold py-2 text-sm uppercase tracking-wide hover:opacity-90 transition-opacity disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed"
        disabled={busy}
        type="submit"
      >
        {busy ? "Saving..." : editingTask ? "Save changes" : "Add task"}
      </button>

      {editingTask && (
        <button
          className="border border-border text-foreground py-2 text-sm uppercase tracking-wide hover:bg-muted transition-colors cursor-pointer font-semibold"
          onClick={() => onSubmit(null)}
          type="button"
        >
          Cancel
        </button>
      )}
    </form>
  );
}

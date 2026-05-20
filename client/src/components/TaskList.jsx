const statusConfig = {
  pending: { label: "Pending", className: "bg-secondary text-secondary-foreground" },
  in_progress: { label: "In Progress", className: "bg-accent text-accent-foreground" },
  completed: { label: "Done", className: "bg-muted text-muted-foreground" },
};

const EditIcon = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
  </svg>
);

const TrashIcon = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
    <polyline points="3 6 5 6 21 6" />
    <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
    <path d="M10 11v6M14 11v6M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
  </svg>
);

export function TaskList({ tasks, onEdit, onDelete, busyTaskId }) {
  if (tasks.length === 0) {
    return (
      <div className="border border-border bg-card text-card-foreground p-8 text-center">
        <div className="text-2xl mb-2">—</div>
        <p className="text-sm text-muted-foreground font-mono">No tasks yet. Add one.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-0">
      {tasks.map((task, i) => {
        const status = statusConfig[task.status] ?? statusConfig.pending;
        return (
          <div
            key={task.id}
            className={`flex items-center gap-3 px-4 py-3 bg-card text-card-foreground border border-border ${i > 0 ? "border-t-0" : ""} hover:bg-muted transition-colors group`}
          >
            <span className={`text-xs font-mono font-bold px-2 py-0.5 shrink-0 ${status.className}`}>
              {status.label}
            </span>

            <div className="flex-1 min-w-0">
              <div className="text-sm font-medium truncate">{task.title}</div>
              {task.description && (
                <div className="text-xs text-muted-foreground truncate">{task.description}</div>
              )}
            </div>

            <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                className="border border-border p-1.5 bg-background text-foreground hover:bg-muted transition-colors cursor-pointer"
                onClick={() => onEdit(task)}
                title="Edit"
                type="button"
              >
                <EditIcon />
              </button>
              <button
                className="border border-border p-1.5 bg-background text-primary hover:bg-secondary hover:border-primary transition-colors cursor-pointer disabled:opacity-40"
                disabled={busyTaskId === task.id}
                onClick={() => onDelete(task.id)}
                title="Delete"
                type="button"
              >
                {busyTaskId === task.id ? <span className="text-xs font-mono">…</span> : <TrashIcon />}
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}

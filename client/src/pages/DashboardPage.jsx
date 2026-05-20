import { useEffect, useState } from "react";
import { toast } from "sonner";

import { api } from "../api/client";
import { TaskForm } from "../components/TaskForm";
import { TaskList } from "../components/TaskList";
import { useAuthStore } from "../stores/authStore";

export function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const hydrateUser = useAuthStore((s) => s.hydrateUser);
  const [tasks, setTasks] = useState([]);
  const [users, setUsers] = useState([]);
  const [editingTask, setEditingTask] = useState(null);
  const [busy, setBusy] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState(null);

  async function loadDashboard() {
    try {
      // hydrateUser re-validates the access_token cookie and refreshes user state.
      // All api.* calls rely on cookies sent automatically via withCredentials.
      const refreshedUser = (await hydrateUser()) || user;
      const [taskItems, adminUsers] = await Promise.all([
        api.getTasks(),
        refreshedUser?.role === "admin" ? api.getUsers() : Promise.resolve([]),
      ]);
      setTasks(taskItems);
      setUsers(adminUsers);
    } catch (e) {
      toast.error(e.message || "Failed to load dashboard.");
    }
  }

  useEffect(() => { loadDashboard(); }, []);

  async function handleSubmit(payload) {
    if (!payload) { setEditingTask(null); return; }
    setBusy(true);
    try {
      if (editingTask) {
        await api.updateTask(editingTask.id, payload);
        toast.success("Task updated.");
      } else {
        await api.createTask(payload);
        toast.success("Task created.");
      }
      setEditingTask(null);
      await loadDashboard();
    } catch (e) {
      toast.error(e.message || "Failed to save task.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(taskId) {
    setBusyTaskId(taskId);
    try {
      await api.deleteTask(taskId);
      toast.success("Task deleted.");
      if (editingTask?.id === taskId) setEditingTask(null);
      await loadDashboard();
    } catch (e) {
      toast.error(e.message || "Failed to delete task.");
    } finally {
      setBusyTaskId(null);
    }
  }

  const pending = tasks.filter((t) => t.status === "pending").length;
  const inProgress = tasks.filter((t) => t.status === "in_progress").length;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-bold text-xl">Tasks</h1>
        <p className="text-xs text-muted-foreground font-mono mt-0.5">
          {user?.name} / <span className="text-primary">{user?.role}</span>
        </p>
      </div>

      <div className="grid grid-cols-3 gap-0 border border-border max-sm:grid-cols-1">
        {[
          { label: "Total", value: tasks.length, accent: "text-foreground" },
          { label: "In Progress", value: inProgress, accent: "text-accent" },
          { label: "Done", value: tasks.filter((t) => t.status === "completed").length, accent: "text-primary" },
        ].map((stat, i) => (
          <div
            key={stat.label}
            className={`p-4 bg-card ${i < 2 ? "border-r border-border max-sm:border-r-0 max-sm:border-b" : ""}`}
          >
            <div className="text-xs text-muted-foreground font-mono uppercase tracking-wide mb-1">
              {stat.label}
            </div>
            <div className={`text-3xl font-bold font-mono ${stat.accent}`}>{stat.value}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-[280px_1fr] gap-4 items-start max-md:grid-cols-1">
        <TaskForm busy={busy} editingTask={editingTask} onSubmit={handleSubmit} />

        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono font-bold uppercase tracking-wide text-muted-foreground">
              {user?.role === "admin" ? "All tasks" : "Your tasks"}
            </span>
            <span className="text-xs font-mono bg-secondary text-secondary-foreground px-2 py-0.5">
              {pending} pending
            </span>
          </div>
          <TaskList
            busyTaskId={busyTaskId}
            onDelete={handleDelete}
            onEdit={setEditingTask}
            tasks={tasks}
          />
        </div>
      </div>

      {user?.role === "admin" && users.length > 0 && (
        <div className="flex flex-col gap-0 border border-border">
          <div className="px-4 py-2 bg-muted border-b border-border">
            <span className="text-xs font-mono font-bold uppercase tracking-wide text-muted-foreground">
              Users ({users.length})
            </span>
          </div>
          {users.map((u, i) => (
            <div
              key={u.id}
              className={`flex items-center justify-between px-4 py-3 bg-card text-card-foreground ${i > 0 ? "border-t border-border" : ""}`}
            >
              <div>
                <div className="text-sm font-medium">{u.name}</div>
                <div className="text-xs text-muted-foreground font-mono">{u.email}</div>
              </div>
              <span className={`text-xs font-mono font-bold px-2 py-0.5 ${u.role === "admin" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}>
                {u.role}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

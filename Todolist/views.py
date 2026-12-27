"""Exactly the create/read/update/status/delete features of the two sprints."""
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from .forms import TodoForm
from .models import Todo


@require_http_methods(["GET", "POST"])
def task_list(request):
    """Show every saved task and handle the new-task form (Sprint 1)."""
    if request.method == "POST":
        form = TodoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("task_list")
    else:
        form = TodoForm()

    return render(request, "Todolist/task_list.html", {
        "form": form,
        "tasks": Todo.objects.all(),
    })


@require_http_methods(["GET", "POST"])
def edit_task(request, pk):
    """Edit only the title and optional description of an existing task."""
    task = get_object_or_404(Todo, pk=pk)
    if request.method == "POST":
        form = TodoForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect("task_list")
    else:
        form = TodoForm(instance=task)

    return render(request, "Todolist/edit_task.html", {
        "form": form,
        "task": task,
    })


@require_POST
def toggle_task(request, pk):
    """Switch pending <-> done, saving the new state in SQLite."""
    task = get_object_or_404(Todo, pk=pk)
    task.status = "done" if task.status == "pending" else "pending"
    task.save(update_fields=["status"])
    return redirect("task_list")


@require_POST
def delete_task(request, pk):
    """Delete a task on POST only; unknown IDs return HTTP 404."""
    task = get_object_or_404(Todo, pk=pk)
    task.delete()
    return redirect("task_list")

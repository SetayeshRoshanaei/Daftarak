from django.urls import path

from .views import delete_task, edit_task, task_list, toggle_task

urlpatterns = [
    path("", task_list, name="task_list"),
    path("tasks/<int:pk>/edit/", edit_task, name="edit_task"),
    path("tasks/<int:pk>/toggle/", toggle_task, name="toggle_task"),
    path("tasks/<int:pk>/delete/", delete_task, name="delete_task"),
]

from django.contrib.auth.models import User
from django.db import models


class Task(models.Model):
    STATUS_IN_PROGRESS = 'in-progress'
    STATUS_COMPLETE = 'complete'
    STATUS_ON_HOLD = 'on-hold'

    STATUS_CHOICES = [
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETE, 'Complete'),
        (STATUS_ON_HOLD, 'On Hold'),
    ]
    VALID_STATUSES = {choice[0] for choice in STATUS_CHOICES}

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    description = models.TextField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_IN_PROGRESS,
    )
    complete_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}'s Task: {self.description[:50]}"

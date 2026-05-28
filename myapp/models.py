from django.db import models
from django.contrib.auth.models import User
from imagekit.models import ProcessedImageField
from imagekit.processors import ResizeToFill


class MyModel(models.Model): # Must inherit from models.Model
    name = models.CharField(max_length=100)


# Create your models here.
class Profile(models.Model):    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True)


class Task(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    assigned_at = models.DateTimeField(null=True, blank=True)
    assignee_notified_at = models.DateTimeField(null=True, blank=True, help_text='When assignee last clicked Notify buddy')
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='image_url/', null=True, blank=True)
    description = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)   
    created_at = models.DateTimeField(auto_now_add=True)
    priority = models.CharField(max_length=1, choices=[('L', 'Low'), ('M', 'Medium'), ('H', 'High')], default='M')
    due_date = models.DateField(null=True, blank=True)
   
    def __str__(self):
        return self.title     

class TaskImage(models.Model):
    task = models.ForeignKey(
        Task, 
        related_name='task_images', # <--- THIS must match the serializer
        on_delete=models.CASCADE
    )
    image = models.ImageField(upload_to='image_url/', null=True, blank=True)

    
# Create your views here.
import os
from urllib import request
from django.conf import settings
from django.shortcuts import render
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.response import Response
from rest_framework import status

from .models import Task,TaskImage
from .serializers import RegisterSerializer, LoginSerializer, UserSerializer, TaskSerializer, TaskImageSerializer
import random

# Create your views here.
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer 
    

class LoginView(generics.GenericAPIView):
    serializer_class =  LoginSerializer    
    def post(self,request, *args, **kwargs) :
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)

        if user is not None  :
            refresh = RefreshToken.for_user(user)
            user_serializer = UserSerializer(user)
            return Response({
                 'refresh':str(refresh),
                 'access':str(refresh.access_token),
                 'user':user_serializer.data
            })
        else : 
            return Response ({'detail':'Invaild credentials'},status=401)
    

class DashboardView(APIView) :
    permission_classes = (IsAuthenticated,)
    def get(self, request) :  
        user = request.user
        user_serializer = UserSerializer(user)
        return Response({
            'message':'weclome to dashboard !',
            'user' : user_serializer.data
        },200)
    def dashboard_view(request):
       return render(request, 'dashboard.html')
    

class TaskAddView(APIView):
    """Create task with optional multiple images. Images stored in TaskImage + Task.image (PostgreSQL) + local media."""
    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def post(self, request):
        from .serializers import TaskSerializer
        title = request.data.get('title') or request.POST.get('title', '').strip()
        description = request.data.get('description') or request.POST.get('description', '')
        priority = request.data.get('priority') or request.POST.get('priority', 'M')
        due_date = request.data.get('due_date') or request.POST.get('due_date') or None
        if not title:
            return Response({"detail": "Title is required."}, status=status.HTTP_400_BAD_REQUEST)
        task = Task.objects.create(
            user=request.user,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            is_completed=False
        )
        files = request.FILES.getlist('image') or request.FILES.getlist('images') or []
        for f in files:
            if f and getattr(f, 'name', None):
                f.seek(0)
                TaskImage.objects.create(task=task, image=f)
        # Sync first image to Task.image so myapp_task.image is populated in PostgreSQL
        first_img = task.task_images.order_by('id').first()
        if first_img and first_img.image:
            fh = first_img.image.open('rb')
            try:
                task.image.save(os.path.basename(first_img.image.name), fh, save=True)
            finally:
                fh.close()
        return Response(TaskSerializer(task, context={'request': request}).data, status=status.HTTP_201_CREATED)


class TaskReadView(generics.ListAPIView):
    serializer_class = TaskSerializer
    permission_classes = (IsAuthenticated,)                

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user).prefetch_related('task_images')


class TaskModifyView(generics.UpdateAPIView):
    serializer_class = TaskSerializer
    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user).prefetch_related('task_images')
    

class TaskRemoveView(generics.DestroyAPIView):
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)
    
  
class UserSearchView(APIView):
    """Search registered users by username (for assigning tasks). Excludes current user."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        q = (request.GET.get('q') or '').strip()     
        if len(q) < 2:
            return Response([])
        users = User.objects.filter(username__icontains=q).exclude(pk=request.user.pk)[:10]
        return Response(UserSerializer(users, many=True).data)


class TaskAssignView(APIView):
    """Assign a task to another user. Only task owner can assign. Optionally notify assignee."""
    permission_classes = (IsAuthenticated,)

    def patch(self, request, pk):
        task = Task.objects.filter(user=request.user, pk=pk).first()
        if not task:
            return Response({'detail': 'Task not found.'}, status=404)
        assign_to_id = request.data.get('assigned_to_id')
        notify = request.data.get('notify', False)
        if assign_to_id is None:
            task.assigned_to = None
            task.assigned_at = None
        else:
            try:
                assign_to = User.objects.get(pk=int(assign_to_id))
                task.assigned_to = assign_to
                task.assigned_at = timezone.now()
            except (User.DoesNotExist, ValueError):
                return Response({'detail': 'User not found.'}, status=400)
        task.save()
        # TODO: if notify, send email or in-app notification to assignee
        return Response(TaskSerializer(task).data)


class AssignedToMeView(generics.ListAPIView):
    """Tasks assigned to the current user (from other users)."""
    serializer_class = TaskSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Task.objects.filter(assigned_to=self.request.user).select_related('user', 'assigned_to').order_by('-assigned_at')



class AssignedTaskCompleteView(APIView):
    """Allow assignee to mark an assigned task as completed and inform the assigner."""
    permission_classes = (IsAuthenticated,)

    def post(self, request, pk):
        task = Task.objects.filter(assigned_to=request.user, pk=pk).first()
        if not task:
            return Response({'detail': 'Task not found or not assigned to you.'}, status=404)
        task.is_completed = True
        task.save()
        # TODO: notify assigner (task.user) e.g. email or in-app notification
        return Response(TaskSerializer(task).data)

                                                                        
class AssigneeNotifyAssignerView(APIView):
    """Assignee notifies the assigner (task owner). Records timestamp so assigner sees notify status."""
    permission_classes = (IsAuthenticated,)

    def post(self, request, pk):
        task = Task.objects.filter(assigned_to=request.user, pk=pk).first()
        if not task:
            return Response({'detail': 'Task not found or not assigned to you.'}, status=404)
        task.assignee_notified_at = timezone.now()
        task.save()
        return Response(TaskSerializer(task).data)


class TaskImageView(generics.ListAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = TaskSerializer
    def get_queryset(self):
        return Task.objects.filter(user=self.request.user).exclude(image='')

def modify_task(request, task_id):
    task = Task.objects.get(id=task_id)
    serializer = TaskSerializer(task, data=request.data, partial=True, context={'request':request}) # partial=True is key!
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)  
    return Response(serializer.errors, status=400)


def get_tasks(request):
    tasks = Task.objects.all()
    # You MUST have context={'request': request} here!
    serializer = TaskSerializer(tasks, many=True, context={'request': request})
    return Response(serializer.data)  
    
    
class TaskImageAPIView(APIView):
    """API endpoint to upload images for a task. Saves to TaskImage + Task.image (PostgreSQL)."""
    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    def get(self,request, *args, **kwargs):
        images = TaskImage.objects.all()
        serializer = TaskImageSerializer(images, many=True, context={'request': request})
        return Response(serializer.data, status=200)

    queryset = TaskImage.objects.all()
    serializer_class = TaskImageSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # We pass the task_id in the request dat  a from Flask
        serializer.save()
    
    def patch(self, request, pk):
        """pk = task_id from URL path dashboard/image/<int:pk>/"""
        uploaded_files = request.FILES.getlist('images')
        if not uploaded_files:
            return Response({"error": "No images provided"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            task = Task.objects.get(id=pk)
        except Task.DoesNotExist:
            return Response({"error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)
        if task.user_id != request.user.id:
            return Response({"error": "Not allowed"}, status=status.HTTP_403_FORBIDDEN)


        result = []
        for f in uploaded_files:
            if f and getattr(f, 'name', None):
                f.seek(0)
                new_image = TaskImage.objects.create(task=task, image=f)
                result.append(new_image.id)
        # Sync first image to Task.image if null (so myapp_task.image populated in PostgreSQL)
        if result and not task.image:    
            first_ti = TaskImage.objects.get(id=result[0])
            if first_ti.image:
                fh = first_ti.image.open('rb')
                try:
                    task.image.save(os.path.basename(first_ti.image.name), fh, save=True)
                finally:
                    fh.close()

        return Response({
            "message": f"Successfully uploaded {len(result)} images",
            "uploaded_ids": result
        }, status=status.HTTP_201_CREATED)      
  

class TaskImageDeleteView(APIView): 
    permission_classes = (IsAuthenticated,)
 
    def delete(self, request, pk):
        try:
            image = TaskImage.objects.get(id=pk)
            if image.task.user_id != request.user.id:
                return Response({"error": "Not allowed"}, status=status.HTTP_403_FORBIDDEN)
            if image.image and hasattr(image.image, 'path') and image.image.path:
                if os.path.exists(image.image.path):
                    os.remove(image.image.path)
            image.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except TaskImage.DoesNotExist:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND) 
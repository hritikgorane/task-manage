#api creating help
from rest_framework import serializers
from  django.contrib.auth.models import User
from .models import Task, TaskImage

# user model
class UserSerializer(serializers.ModelSerializer) :
  class Meta :
    model = User
    fields = ('id','username','email')

# user registation
class RegisterSerializer(serializers.ModelSerializer): 
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email'),
            password=validated_data['password']  
        )
        return user
 
# user login 
class LoginSerializer(serializers.Serializer) :
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
  
# user task  
class TaskSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.SerializerMethodField()
    owner_username = serializers.SerializerMethodField()
    priority_display = serializers.SerializerMethodField()
    
    image_url = serializers.SerializerMethodField()
    task_images = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'created_at', 'priority', 
            'priority_display', 'due_date', 'is_completed', 'user', 
            'owner_username', 'assigned_to', 'assigned_to_username', 
            'assigned_at', 'assignee_notified_at', 'image_url', 'image',
            'task_images',
        ]
        read_only_fields = ['user', 'created_at', 'assigned_at', 'image_url', 'task_images'] 
             
    def get_image_url(self, obj):
        # Primary image: first task_image or Task.image
        task_images = obj.task_images.all().order_by('id')
        if task_images.exists():
            ti = task_images.first()
            if ti.image:
                request = self.context.get('request')
                if request:
                    return request.build_absolute_uri(ti.image.url)
                return ti.image.url
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None
                                 
    def get_task_images(self, obj):
        """List of {id, image_url} for each image - enables per-image CRUD (delete)."""
        result = []
        for ti in obj.task_images.all().order_by('id'):
            url = None
            if ti.image:
                request = self.context.get('request')
                if request:
                    url = request.build_absolute_uri(ti.image.url)
                else:
                    url = ti.image.url
            result.append({'id': ti.id, 'image_url': url})
        # Fallback: if no task_images but Task.image exists, include it as virtual entry
        if not result and obj.image:
            request = self.context.get('request')
            url = request.build_absolute_uri(obj.image.url) if self.context.get('request') else obj.image.url
            result.append({'id': None, 'image_url': url})  # id=None means Task.image, no TaskImage delete
        return result   
                                                                       
    def get_assigned_to_username(self, obj):
        return obj.assigned_to.username if obj.assigned_to else None

    def get_owner_username(self, obj):
        return obj.user.username if obj.user else None

    def get_priority_display(self, obj):
        # This calls the standard Django 'get_FOO_display()' method
        return obj.get_priority_display() if obj.priority else None 
    
# user image
    
class TaskImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
 
    class Meta:
        model = TaskImage
        # TaskImage has 'image', so this is correct here
        fields = ['id', 'task', 'image', 'image_url']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image and hasattr(obj.image, 'url'):
            image_url = obj.image.url
            if request:
                return request.build_absolute_uri(image_url)
            return image_url
        return None        
           
                 
    
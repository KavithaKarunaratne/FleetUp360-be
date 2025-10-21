from django.db import models
from django.contrib.auth import get_user_model
import hashlib
import os

# Create your models here.

class Document(models.Model):
    file_name = models.CharField(max_length=255)
    file_hash = models.CharField(max_length=255, unique=True)
    file_url = models.URLField(max_length=500)
    uploaded_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    
    def __str__(self):
        return self.file_name

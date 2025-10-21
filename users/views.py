from django.contrib.auth import get_user_model, authenticate
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.tokens import AccessToken
from .serializers import ChangePasswordSerializer, LoginSerializer, UserProfileSerializer, DocumentSerializer
from .models import Document
from django.utils.translation import gettext as _
from django.core.files.storage import default_storage
from django.conf import settings
import hashlib
import os

class UserLoginAPIView(APIView):
    authentication_classes = []   # optional: avoids CSRF/session auth in Postman
    permission_classes = []       # optional: open endpoint

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        User = get_user_model()
        user = User.objects.filter(email=email).first()
        if not user:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        user = authenticate(username=user.get_username(), password=password)
        if not user:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        token = AccessToken.for_user(user)
        return Response({
            "data": {
                "access_token": str(token),
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                }
            },
            "message": "User retrieved successfully",
            "status": "success",
            "code": 200
        }, status=status.HTTP_200_OK)

class UserProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]  # Require the user to be authenticated

    def get(self, request, id):
        User = get_user_model()  # Get the user model
        try:
            user = User.objects.get(id=id)
            serializer = UserProfileSerializer(user)  # Serialize the user instance
            return Response({
                "data": serializer.data,
                "message": "Data received successfully",
                "status": "success",
                "code": 200
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, id):
        User = get_user_model()
        try:
            user = User.objects.get(id=id)
            user.email = request.data.get('email', user.email)
            user.username = request.data.get('username', user.username)
            user.first_name = request.data.get('first_name', user.first_name)
            user.last_name = request.data.get('last_name', user.last_name)

            user.save()  
            serializer = UserProfileSerializer(user)

            return Response({
                "data": serializer.data,
                "message": "User updated successfully",
                "status": "success",
                "code": 200
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        user = request.user  # Adjust if you're not passing the user by ID
        serializer = ChangePasswordSerializer(data=request.data)

        if serializer.is_valid():
            if not user.check_password(serializer.validated_data['old_password']):
                return Response({"detail": _("Old password is not correct.")}, status=status.HTTP_400_BAD_REQUEST)

            if serializer.validated_data['new_password'] != serializer.validated_data['confirm_password']:
                return Response({"detail": _("New passwords don't match.")}, status=status.HTTP_400_BAD_REQUEST)

            user.set_password(serializer.validated_data['new_password'])
            user.save()

            return Response({
                "message": "Password changed successfully",
                "status": "success",
                "code": 200
            }, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DocumentUploadView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            if 'file' not in request.FILES:
                return Response({
                    "error": "No file provided",
                    "status": "error",
                    "code": 400
                }, status=status.HTTP_400_BAD_REQUEST)
            
            uploaded_file = request.FILES['file']
            file_name = uploaded_file.name
            
            file_content = uploaded_file.read()
            hash_object = hashlib.md5(file_content)
            file_extension = file_name.split('.')[-1].lower() if '.' in file_name else ''
            file_hash = f"{hash_object.hexdigest()}.{file_extension}"
            
            if Document.objects.filter(file_hash=file_hash).exists():
                existing_document = Document.objects.get(file_hash=file_hash)
                serializer = DocumentSerializer(existing_document)
                return Response({
                    "data": serializer.data,
                    "message": "Document already exists",
                    "status": "success",
                    "code": 200
                }, status=status.HTTP_200_OK)
            
           
            file_path = f"documents/{file_hash}"
            saved_path = default_storage.save(file_path, uploaded_file)
            
            
            file_url = f"{settings.MEDIA_URL}{saved_path}"
            
        
            document = Document.objects.create(
                file_name=file_name,
                file_hash=file_hash,
                file_url=file_url,
                uploaded_by=request.user
            )
            
            serializer = DocumentSerializer(document)
            return Response({
                "data": serializer.data,
                "message": "Document Uploaded successfully",
                "status": "success",
                "code": 200
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "error": f"Upload failed: {str(e)}",
                "status": "error",
                "code": 500
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
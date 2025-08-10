import json
import requests
from django.contrib.auth import login, get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from datetime import datetime

import logging

logger = logging.getLogger(__name__)
User = get_user_model()

@csrf_exempt
@require_http_methods(["POST"])
def google_oauth(request):
    try:
        # Parse request data
        data = json.loads(request.body)
        token = data.get('token')
        
        logger.info(f"🔍 Received token: {token[:50]}..." if token else "No token received")
        
        if not token:
            return JsonResponse({'error': 'Token is required'}, status=400)
        
        # Verify Google token
        try:
            idinfo = id_token.verify_oauth2_token(
                token, 
                google_requests.Request(), 
                settings.GOOGLE_CLIENT_ID,
                clock_skew_in_seconds=10  # Allow 10 seconds tolerance
            )
            
            logger.info(f"✅ Token verified successfully")
            logger.info(f"🔍 User info from Google: {idinfo}")
            
            # Extract user information
            google_id = idinfo['sub']
            email = idinfo['email']
            first_name = idinfo.get('given_name', '')
            last_name = idinfo.get('family_name', '')
            profile_picture = idinfo.get('picture', '')
            
            # Check if user exists, create if not
            try:
                user = User.objects.get(email=email)
                created = False
                logger.info(f"Existing user found: {email}")
                
                # Update existing user
                user.google_id = google_id
                user.profile_picture = profile_picture
                if not user.first_name:
                    user.first_name = first_name
                if not user.last_name:
                    user.last_name = last_name
                user.save()
                
            except User.DoesNotExist:
                # Create new user
                user = User(
                    google_id=google_id,
                    email=email,
                    username=email,
                    first_name=first_name,
                    last_name=last_name,
                    profile_picture=profile_picture,
                    date_joined=datetime.now(),
                    is_active=True
                )
                user.save()
                created = True
                logger.info(f"New user created: {email}")
            
            login(request, user)
            logger.info(f"✅ User logged in successfully: {user.email}")
            
            # Return success response
            return JsonResponse({
                'success': True,
                'user': {
                    'id': str(user.id),
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'profile_picture': user.profile_picture,
                },
                'created': created
            })
            
        except ValueError as e:
            logger.error(f"Token verification failed: {e}")
            return JsonResponse({'error': f'Invalid token: {str(e)}'}, status=400)
        
        except Exception as e:
            logger.error(f"Google verification error: {e}")
            return JsonResponse({'error': f'Google verification error: {str(e)}'}, status=500)
            
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return JsonResponse({'error': f'Unexpected error: {str(e)}'}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    return JsonResponse({'success': True})

@require_http_methods(["GET"])
def user_profile(request):
    if request.user.is_authenticated:
        return JsonResponse({
            'user': {
                'id': request.user.id,
                'email': request.user.email,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'profile_picture': getattr(request.user, 'profile_picture', ''),
            }
        })
    return JsonResponse({'error': 'Not authenticated'}, status=401)
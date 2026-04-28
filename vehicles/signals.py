from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import VehicleProfile
import random

@receiver(post_save, sender=User)
def create_vehicle_profile(sender, instance, created, **kwargs):
    if created:
        # Determine role
        role = 'user'
        if instance.is_superuser or instance.is_staff:
            role = 'admin'
        
        # Generate a unique vehicle_id
        if role == 'admin':
            prefix = "ADM"
        else:
            prefix = "VEH"
            
        vehicle_id = f"{prefix}-{instance.username[:10]}-{random.randint(1000, 9999)}"
        
        # Ensure we don't have a profile already (though if created is True, shouldn't happen)
        VehicleProfile.objects.get_or_create(
            user=instance,
            defaults={
                'role': role,
                'vehicle_id': vehicle_id,
                'vehicle_type': 'Admin Console' if role == 'admin' else 'Car',
            }
        )

@receiver(post_save, sender=User)
def save_vehicle_profile(sender, instance, **kwargs):
    if hasattr(instance, 'vehicle_profile'):
        instance.vehicle_profile.save()

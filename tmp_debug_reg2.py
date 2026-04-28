from django.contrib.auth.models import User
from vehicles.models import VehicleProfile
import uuid
from django.db import transaction

print('existing profile user_ids', list(VehicleProfile.objects.values_list('user_id', flat=True)))

try:
    with transaction.atomic():
        u = User.objects.create_user(username='testuserY', email='testy@example.com', password='TestPass123')
        print('created user id', u.id)
        existing = list(VehicleProfile.objects.filter(user_id=u.id).values_list('id', 'user_id', 'vehicle_id'))
        print('profiles for new user before create', existing)
        vid = 'VH-' + uuid.uuid4().hex[:12].upper()
        print('candidate vid', vid)
        if VehicleProfile.objects.filter(user_id=u.id).exists():
            print('exists before create')
        else:
            print('does not exist before create')
        VehicleProfile.objects.create(user=u, vehicle_id=vid, vehicle_type='Car', location='Hyderabad', role='user')
        print('created profile', u.vehicle_profile.id, u.vehicle_profile.user_id)
except Exception as e:
    print('exception', type(e).__name__, e)

print('final existing profile user_ids', list(VehicleProfile.objects.values_list('user_id', flat=True)))

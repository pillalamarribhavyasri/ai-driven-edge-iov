from django.contrib.auth.models import User
from vehicles.models import VehicleProfile
import uuid
from django.db import transaction

print('before users', [(u.id, u.username) for u in User.objects.all()])
print('before profiles', [(p.id, p.user_id, p.vehicle_id) for p in VehicleProfile.objects.all()])

try:
    with transaction.atomic():
        u = User.objects.create_user(username='testuserX', email='testx@example.com', password='TestPass123')
        print('created user id', u.id)
        vid = 'VH-' + uuid.uuid4().hex[:12].upper()
        print('candidate vid', vid)
        print('profile exists for user_id 10?', VehicleProfile.objects.filter(user_id=10).exists())
        print('profile exists for user id', u.id, VehicleProfile.objects.filter(user_id=u.id).exists())
        while VehicleProfile.objects.filter(vehicle_id=vid).exists():
            vid = 'VH-' + uuid.uuid4().hex[:12].upper()
        VehicleProfile.objects.create(user=u, vehicle_id=vid, vehicle_type='Car', location='Hyderabad', role='user')
        print('profile created')
except Exception as e:
    print('exception', type(e).__name__, e)

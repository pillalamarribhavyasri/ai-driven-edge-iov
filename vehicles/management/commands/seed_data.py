"""
Management command to seed the database with initial data.
Run: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from vehicles.models import VehicleProfile
from edge_computing.models import EdgeServer
from task_offloading.models import CloudServer
from security_module.models import AccessControlPolicy
from blockchain_module.blockchain_service import create_genesis_block
import random


class Command(BaseCommand):
    help = 'Seed initial data for IoV EdgeChain system'

    def handle(self, *args, **options):
        self.stdout.write('[*] Seeding IoV EdgeChain database...\n')

        # 1. Create Admin User
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', 'admin@iov.com', 'admin123')
            VehicleProfile.objects.create(
                user=admin,
                vehicle_id='VH-ADMIN001',
                vehicle_type='Admin',
                location='Control Center',
                role='admin',
            )
            self.stdout.write(self.style.SUCCESS('[OK] Admin user created (admin / admin123)'))
        else:
            self.stdout.write('Admin user already exists')

        # 2. Create Demo User
        if not User.objects.filter(username='driver1').exists():
            user = User.objects.create_user('driver1', 'driver1@iov.com', 'driver123')
            VehicleProfile.objects.create(
                user=user,
                vehicle_id='VH-DRV00001',
                vehicle_type='Car',
                location='Sector 5, Delhi',
                role='user',
            )
            self.stdout.write(self.style.SUCCESS('[OK] Demo driver created (driver1 / driver123)'))

        # 3. Edge Servers
        servers = [
            {'name': 'Edge Server Alpha', 'server_id': 'ES-001', 'location': 'Zone A, NH8', 'capacity': 100, 'current_load': random.uniform(20, 60), 'ip_address': '192.168.1.10'},
            {'name': 'Edge Server Beta', 'server_id': 'ES-002', 'location': 'Zone B, Ring Road', 'capacity': 100, 'current_load': random.uniform(30, 70), 'ip_address': '192.168.1.11'},
            {'name': 'Edge Server Gamma', 'server_id': 'ES-003', 'location': 'Zone C, Outer Ring', 'capacity': 100, 'current_load': random.uniform(10, 50), 'ip_address': '192.168.1.12'},
        ]
        for s in servers:
            EdgeServer.objects.get_or_create(server_id=s['server_id'], defaults=s)
        self.stdout.write(self.style.SUCCESS(f'[OK] {len(servers)} edge servers created'))

        # 4. Cloud Servers
        clouds = [
            {'name': 'AWS Cloud Node', 'region': 'ap-south-1', 'capacity': 10000, 'current_load': random.uniform(20, 50), 'latency_base': 55.0},
            {'name': 'Azure Cloud Node', 'region': 'centralindia', 'capacity': 8000, 'current_load': random.uniform(25, 45), 'latency_base': 60.0},
        ]
        for c in clouds:
            CloudServer.objects.get_or_create(name=c['name'], defaults=c)
        self.stdout.write(self.style.SUCCESS(f'[OK] {len(clouds)} cloud servers created'))

        # 5. ABE Access Control Policies
        policies = [
            ('user', 'hazard_reports', True, False, False),
            ('user', 'blockchain_txs', True, True, False),
            ('user', 'task_offload', True, True, False),
            ('admin', 'hazard_reports', True, True, True),
            ('admin', 'blockchain_txs', True, True, True),
            ('admin', 'user_management', True, True, True),
            ('admin', 'system_config', True, True, True),
            ('node', 'ddqn_decisions', True, True, False),
            ('node', 'blockchain_txs', True, True, False),
        ]
        for role, res, r, w, d in policies:
            AccessControlPolicy.objects.get_or_create(
                role=role, resource=res,
                defaults={'can_read': r, 'can_write': w, 'can_delete': d}
            )
        self.stdout.write(self.style.SUCCESS(f'[OK] {len(policies)} ABE access control policies created'))

        # 6. Genesis Block
        genesis = create_genesis_block()
        self.stdout.write(self.style.SUCCESS(f'[OK] Genesis block created: #{genesis.index}'))

        self.stdout.write('\n' + '='*55)
        self.stdout.write(self.style.SUCCESS('[DONE] IoV EdgeChain seeded successfully!'))
        self.stdout.write('='*55)
        self.stdout.write('\nLogin Credentials:')
        self.stdout.write('   Admin:  username=admin      password=admin123')
        self.stdout.write('   Driver: username=driver1    password=driver123')
        self.stdout.write('\nAccess at: http://127.0.0.1:8000/\n')

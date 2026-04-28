from django.db import models
from django.contrib.auth.models import User


class EncryptedData(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    original_type = models.CharField(max_length=50)
    encrypted_payload = models.TextField()
    encryption_method = models.CharField(max_length=20, default='AES-256')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Encrypted [{self.original_type}] by {self.owner.username}"


class AccessControlPolicy(models.Model):
    ROLE_CHOICES = [('user', 'User'), ('admin', 'Admin'), ('node', 'Edge Node')]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    resource = models.CharField(max_length=100)
    can_read = models.BooleanField(default=True)
    can_write = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ABE: {self.role} → {self.resource}"


class ZKProof(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    challenge = models.CharField(max_length=256)
    proof_hash = models.CharField(max_length=64)
    is_verified = models.BooleanField(default=False)
    verification_time = models.FloatField(null=True, blank=True, help_text='ms')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ZKP for {self.user.username} Verified:{self.is_verified}"


class SecurityAuditLog(models.Model):
    ACTION_CHOICES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('data_access', 'Data Access'),
        ('hazard_submit', 'Hazard Submit'),
        ('admin_action', 'Admin Action'),
        ('encryption', 'Encryption'),
        ('zkp_verify', 'ZKP Verify'),
    ]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=15, choices=ACTION_CHOICES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Audit: {self.action} by {self.user} at {self.timestamp}"

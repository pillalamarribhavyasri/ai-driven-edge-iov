from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
import hashlib, secrets, time

from .models import SecurityAuditLog, ZKProof, AccessControlPolicy, EncryptedData
from cryptography.fernet import Fernet
import base64


def get_or_create_fernet_key():
    """Simple fixed key for demo purposes."""
    raw = b'iov-blockchain-edge-computing-2024-demo-key!'
    key = base64.urlsafe_b64encode(raw[:32].ljust(32, b'0'))
    return key


@login_required
def security_dashboard_view(request):
    audit_logs = SecurityAuditLog.objects.order_by('-timestamp')[:30]
    zkp_records = ZKProof.objects.filter(user=request.user).order_by('-created_at')[:10]
    policies = AccessControlPolicy.objects.all()
    encrypted_items = EncryptedData.objects.filter(owner=request.user)

    context = {
        'audit_logs': audit_logs,
        'zkp_records': zkp_records,
        'policies': policies,
        'encrypted_items': encrypted_items,
    }
    return render(request, 'security_module/security_dashboard.html', context)


@login_required
def encrypt_data_view(request):
    if request.method == 'POST':
        data_type = request.POST.get('data_type', 'general')
        plaintext = request.POST.get('plaintext', '').encode()

        key = get_or_create_fernet_key()
        f = Fernet(key)
        encrypted = f.encrypt(plaintext).decode()

        EncryptedData.objects.create(
            owner=request.user,
            original_type=data_type,
            encrypted_payload=encrypted,
            encryption_method='Fernet/AES-128',
        )

        SecurityAuditLog.objects.create(
            user=request.user,
            action='encryption',
            description=f'Data encrypted [{data_type}] using Fernet/AES',
            success=True,
        )

        return JsonResponse({'encrypted': encrypted[:50] + '...', 'method': 'Fernet/AES-128', 'status': 'success'})

    return render(request, 'security_module/encrypt.html')


@login_required
def zkp_verify_view(request):
    """Simulates Zero-Knowledge Proof verification."""
    if request.method == 'POST':
        secret_value = request.POST.get('secret_value', '')
        challenge = secrets.token_hex(16)

        # ZKP simulation: hash the secret with challenge, verify without revealing secret
        start = time.time()
        proof_hash = hashlib.sha256(f"{secret_value}:{challenge}".encode()).hexdigest()
        # Simulate verification (in real ZKP, verifier only sees proof, not secret)
        is_verified = len(proof_hash) == 64 and bool(proof_hash)  # always passes as simulation
        elapsed = (time.time() - start) * 1000

        zkp = ZKProof.objects.create(
            user=request.user,
            challenge=challenge,
            proof_hash=proof_hash,
            is_verified=is_verified,
            verification_time=round(elapsed, 3),
        )

        SecurityAuditLog.objects.create(
            user=request.user,
            action='zkp_verify',
            description=f'ZKP verification {"succeeded" if is_verified else "failed"} in {elapsed:.2f}ms',
            success=is_verified,
        )

        return JsonResponse({
            'challenge': challenge,
            'proof_hash': proof_hash[:16] + '...',
            'verified': is_verified,
            'time_ms': round(elapsed, 3),
        })

    return render(request, 'security_module/zkp.html')


@login_required
def access_control_view(request):
    policies = AccessControlPolicy.objects.all()
    return render(request, 'security_module/access_control.html', {'policies': policies})

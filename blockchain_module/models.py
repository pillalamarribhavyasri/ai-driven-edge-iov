from django.db import models
import hashlib
import json


class Block(models.Model):
    index = models.IntegerField(unique=True)
    data = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    previous_hash = models.CharField(max_length=64)
    current_hash = models.CharField(max_length=64, unique=True)
    nonce = models.IntegerField(default=0)
    validator = models.CharField(max_length=100, default='PBFT_Node_1')
    is_genesis = models.BooleanField(default=False)

    class Meta:
        ordering = ['index']

    def compute_hash(self):
        block_string = json.dumps({
            'index': self.index,
            'data': self.data,
            'timestamp': str(self.timestamp),
            'previous_hash': self.previous_hash,
            'nonce': self.nonce,
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

    def __str__(self):
        return f"Block #{self.index} | Hash: {self.current_hash[:16]}..."


class Transaction(models.Model):
    TX_TYPE_CHOICES = [
        ('hazard', 'Hazard Report'),
        ('task', 'Task Offload'),
        ('message', 'Vehicle Message'),
        ('system', 'System Event'),
    ]
    tx_hash = models.CharField(max_length=64, unique=True)
    tx_type = models.CharField(max_length=10, choices=TX_TYPE_CHOICES)
    sender = models.CharField(max_length=100)
    data_payload = models.TextField()
    block = models.ForeignKey(Block, on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    is_validated = models.BooleanField(default=False)
    pbft_votes = models.IntegerField(default=0)
    pbft_required = models.IntegerField(default=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"TX:{self.tx_hash[:16]}... [{self.tx_type}] Validated:{self.is_validated}"


class PBFTConsensus(models.Model):
    PHASE_CHOICES = [
        ('pre-prepare', 'Pre-Prepare'),
        ('prepare', 'Prepare'),
        ('commit', 'Commit'),
        ('complete', 'Complete'),
        ('failed', 'Failed'),
    ]
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE)
    phase = models.CharField(max_length=15, choices=PHASE_CHOICES, default='pre-prepare')
    node_count = models.IntegerField(default=4)
    prepare_votes = models.IntegerField(default=0)
    commit_votes = models.IntegerField(default=0)
    is_committed = models.BooleanField(default=False)
    initiated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def faulty_tolerance(self):
        return (self.node_count - 1) // 3

    def __str__(self):
        return f"PBFT for TX:{self.transaction.tx_hash[:12]}... Phase:{self.phase}"

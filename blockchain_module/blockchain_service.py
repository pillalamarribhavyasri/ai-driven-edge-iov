"""
Blockchain Service Module
Implements: Block creation, PBFT consensus simulation, transaction management
"""
import hashlib
import json
import random
import uuid
from datetime import datetime, timezone


def compute_hash(index, data, timestamp_str, previous_hash, nonce=0):
    block_string = json.dumps({
        'index': index,
        'data': data,
        'timestamp': timestamp_str,
        'previous_hash': previous_hash,
        'nonce': nonce,
    }, sort_keys=True)
    return hashlib.sha256(block_string.encode()).hexdigest()


def generate_tx_hash(data_payload, sender, tx_type):
    raw = f"{sender}:{tx_type}:{data_payload}:{uuid.uuid4()}"
    return hashlib.sha256(raw.encode()).hexdigest()


def create_genesis_block():
    """Create the genesis block if blockchain is empty."""
    from blockchain_module.models import Block
    if Block.objects.filter(is_genesis=True).exists():
        return Block.objects.get(is_genesis=True)

    genesis_data = json.dumps({
        'message': 'Genesis Block - IoV Blockchain Initialized',
        'system': 'Blockchain-Enabled Edge Computing for IoV',
        'version': '1.0'
    })
    ts = datetime.now(timezone.utc).isoformat()
    h = compute_hash(0, genesis_data, ts, '0' * 64, 0)
    block = Block.objects.create(
        index=0,
        data=genesis_data,
        previous_hash='0' * 64,
        current_hash=h,
        nonce=0,
        validator='GENESIS',
        is_genesis=True,
    )
    return block


def get_latest_block():
    from blockchain_module.models import Block
    return Block.objects.order_by('-index').first()


def run_pbft_consensus(transaction):
    """
    Simulates PBFT consensus protocol.
    Returns True if consensus is reached.

    PBFT phases:
    1. Pre-Prepare: Leader broadcasts transaction
    2. Prepare: Nodes validate and vote
    3. Commit: 2f+1 votes needed (f = faulty nodes)
    """
    from blockchain_module.models import PBFTConsensus
    from django.utils import timezone as dj_tz

    # Ensure genesis exists
    create_genesis_block()

    node_count = 4
    faulty_tolerance = (node_count - 1) // 3   # f=1
    required_votes = 2 * faulty_tolerance + 1   # 3 votes

    pbft, _ = PBFTConsensus.objects.get_or_create(
        transaction=transaction,
        defaults={
            'node_count': node_count,
            'phase': 'pre-prepare',
        }
    )

    # Phase 1: Pre-Prepare
    pbft.phase = 'prepare'
    pbft.save()

    # Phase 2: Prepare — simulate node votes (random success 90%)
    prepare_votes = sum(1 for _ in range(node_count) if random.random() > 0.10)
    pbft.prepare_votes = prepare_votes

    if prepare_votes < required_votes:
        pbft.phase = 'failed'
        pbft.save()
        return False, pbft

    # Phase 3: Commit
    pbft.phase = 'commit'
    commit_votes = sum(1 for _ in range(prepare_votes) if random.random() > 0.05)
    pbft.commit_votes = commit_votes

    if commit_votes >= required_votes:
        pbft.phase = 'complete'
        pbft.is_committed = True
        pbft.completed_at = dj_tz.now()
        pbft.save()
        transaction.is_validated = True
        transaction.pbft_votes = commit_votes
        transaction.pbft_required = required_votes
        transaction.save()
        return True, pbft

    pbft.phase = 'failed'
    pbft.save()
    return False, pbft


def add_transaction_to_blockchain(tx_type, sender, data_payload):
    """
    Full pipeline:
    1. Create Transaction
    2. Run PBFT consensus
    3. If validated → create Block
    Returns (transaction, block or None, pbft_result)
    """
    from blockchain_module.models import Block, Transaction
    from django.utils import timezone as dj_tz

    tx_hash = generate_tx_hash(str(data_payload), sender, tx_type)

    transaction = Transaction.objects.create(
        tx_hash=tx_hash,
        tx_type=tx_type,
        sender=sender,
        data_payload=json.dumps(data_payload) if isinstance(data_payload, dict) else str(data_payload),
        is_validated=False,
    )

    success, pbft = run_pbft_consensus(transaction)

    if success:
        latest = get_latest_block()
        if latest is None:
            latest = create_genesis_block()

        new_index = latest.index + 1
        ts = dj_tz.now().isoformat()
        prev_hash = latest.current_hash
        nonce = random.randint(1000, 9999)
        validators = ['PBFT_Node_1', 'PBFT_Node_2', 'PBFT_Node_3']

        h = compute_hash(new_index, transaction.data_payload, ts, prev_hash, nonce)

        block = Block.objects.create(
            index=new_index,
            data=transaction.data_payload,
            previous_hash=prev_hash,
            current_hash=h,
            nonce=nonce,
            validator=random.choice(validators),
        )
        transaction.block = block
        transaction.save()
        return transaction, block, pbft

    return transaction, None, pbft


def verify_blockchain_integrity():
    """Verify all blocks are unmodified (hash chain intact)."""
    from blockchain_module.models import Block
    blocks = Block.objects.order_by('index')
    results = []
    prev_hash = '0' * 64

    for block in blocks:
        if block.is_genesis:
            prev_hash = block.current_hash
            results.append({'block': block, 'valid': True})
            continue

        if block.previous_hash != prev_hash:
            results.append({'block': block, 'valid': False, 'reason': 'Hash chain broken'})
            break

        recomputed = compute_hash(
            block.index, block.data,
            str(block.timestamp), block.previous_hash, block.nonce
        )
        valid = recomputed == block.current_hash
        results.append({'block': block, 'valid': valid,
                        'reason': '' if valid else 'Hash mismatch'})
        prev_hash = block.current_hash

    return results

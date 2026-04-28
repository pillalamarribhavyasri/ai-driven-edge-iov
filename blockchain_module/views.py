from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from .models import Block, Transaction, PBFTConsensus
from .blockchain_service import verify_blockchain_integrity, create_genesis_block


@login_required
def blockchain_dashboard_view(request):
    create_genesis_block()  # Ensure genesis exists
    blocks = Block.objects.order_by('-index')[:20]
    transactions = Transaction.objects.order_by('-created_at')[:20]
    total_blocks = Block.objects.count()
    validated_txs = Transaction.objects.filter(is_validated=True).count()
    pending_txs = Transaction.objects.filter(is_validated=False).count()

    context = {
        'blocks': blocks,
        'transactions': transactions,
        'total_blocks': total_blocks,
        'validated_txs': validated_txs,
        'pending_txs': pending_txs,
    }
    return render(request, 'blockchain_module/blockchain_dashboard.html', context)


@login_required
def block_detail_view(request, block_index):
    block = Block.objects.get(index=block_index)
    transactions = Transaction.objects.filter(block=block)
    return render(request, 'blockchain_module/block_detail.html', {
        'block': block, 'transactions': transactions
    })


@login_required
def verify_view(request):
    results = verify_blockchain_integrity()
    return render(request, 'blockchain_module/verify.html', {'results': results})


@login_required
def pbft_log_view(request):
    pbft_records = PBFTConsensus.objects.order_by('-initiated_at')[:30]
    return render(request, 'blockchain_module/pbft_log.html', {'pbft_records': pbft_records})


def api_blockchain_stats(request):
    from blockchain_module.models import Block, Transaction
    return JsonResponse({
        'total_blocks': Block.objects.count(),
        'validated_txs': Transaction.objects.filter(is_validated=True).count(),
        'pending_txs': Transaction.objects.filter(is_validated=False).count(),
        'hazard_txs': Transaction.objects.filter(tx_type='hazard').count(),
    })

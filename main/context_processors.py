def voting_status(request):
    try:
        from votes.models import StatusVote  
        status_vote = StatusVote.objects.order_by('-id').first()
    except Exception:
        status_vote = None
    return {'status_vote': status_vote}
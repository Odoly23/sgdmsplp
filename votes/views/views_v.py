import json, hashlib, uuid, os, datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from membro.models import Membru
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.utils import timezone
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count
from django.http import JsonResponse
from django.utils import timezone
from votes.models import StatusVote, VotingPlace, VotingResult, VotingAttachment, VotingDelegate
from membro.models import Membru, LocationTL
from custom.models import Village, SubVillage, Position
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from config.decorators import allowed_users
from config.auth_utils import c_user_mem

def c_user_mem(user):
    try:
        return user.membrouser.membro
    except Exception:
        return None
def get_or_create_delegate_group():
    group, _ = Group.objects.get_or_create(name='delegate')
    return group

@login_required
@allowed_users(allowed_roles=['suku'])
def voting_assign_delegate(request):

    user_mem = c_user_mem(request.user)
    if not user_mem:
        messages.error(request, 'La iha pozisaun membro.')
        return redirect('voting-dashboard')

    # ===============================
    # Lokasi user
    # ===============================
    loc = LocationTL.objects.select_related('village').filter(membro=user_mem).first()

    if not loc or not loc.village:
        messages.error(request, 'Lokasaun suku la hetan.')
        return redirect('voting-dashboard')

    # ===============================
    # SubVillage
    # ===============================
    subvillages = SubVillage.objects.filter(
        village=loc.village
    ).order_by('name')

    # ===============================
    # 🔥 FIX: ambil member "Membro" dari Position (OneToOne)
    # ===============================
    membro_list = Membru.objects.filter(
        locationtl__village=loc.village,
        membroposition__position__name="Membro"
    ).select_related(
        'locationtl',
        'membroposition'
    ).distinct().order_by('name')

    # ===============================
    # Existing delegate
    # ===============================
    existing_delegates = {
        d.subvillage_id: d
        for d in VotingDelegate.objects.filter(
            subvillage__village=loc.village
        ).select_related('membro', 'subvillage')
    }

    # ===============================
    # POST (SAVE DIRECT)
    # ===============================
    if request.method == 'POST':

        subvillage_id = request.POST.get('subvillage_id')
        membro_id = request.POST.get('membro_id')
        action = request.POST.get('action')

        if not subvillage_id:
            messages.error(request, "SubVillage la hetan.")
            return redirect('voting-assign-delegate')

        try:
            subvillage = SubVillage.objects.get(
                id=subvillage_id,
                village=loc.village
            )
        except SubVillage.DoesNotExist:
            messages.error(request, 'SubVillage la hetan.')
            return redirect('voting-assign-delegate')

        # ===================== REMOVE =====================
        if action == 'remove':
            old = VotingDelegate.objects.filter(subvillage=subvillage).first()
            if old:
                _remove_delegate_group(old.membro)
                old.delete()

            messages.success(request, 'Delegate remove ona.')
            return redirect('voting-assign-delegate')

        # ===================== ASSIGN =====================
        if not membro_id:
            messages.error(request, "Membro la hetan.")
            return redirect('voting-assign-delegate')

        try:
            membro = Membru.objects.get(id=membro_id)
        except Membru.DoesNotExist:
            messages.error(request, 'Membro la hetan.')
            return redirect('voting-assign-delegate')

        # hapus old delegate (1 subvillage = 1 delegate)
        old = VotingDelegate.objects.filter(subvillage=subvillage).first()
        if old:
            _remove_delegate_group(old.membro)
            old.delete()

        # create new delegate
        VotingDelegate.objects.create(
            subvillage=subvillage,
            membro=membro,
            assigned_by=user_mem
        )

        # add group
        membro_user = getattr(membro, "membrouser", None)
        if membro_user:
            delegate_group = get_or_create_delegate_group()
            membro_user.user.groups.add(delegate_group)

        messages.success(
            request,
            f'{membro.name} jadi delegate ba {subvillage.name}'
        )

        return redirect('voting-assign-delegate')

    # ===============================
    # CONTEXT
    # ===============================
    context = {
        'title': 'Hili Delegate Votasaun',
        'subvillages': subvillages,
        'existing_delegates': existing_delegates,
        'membro_suku': membro_list,
        'loc': loc,
    }

    return render(request, 'votasaun/assign_delegate.html', context)

def _remove_delegate_group(membro):
    try:
        delegate_group = Group.objects.get(name='delegate')
        membro_user    = membro.membrouser
        membro_user.user.groups.remove(delegate_group)
    except Exception:
        pass

@login_required
@allowed_users(allowed_roles=['staff', 'postu', 'admin', 'ald', 'suku'])
def voting_dashboard(request):
    group    = request.user.groups.all()[0].name
    user_mem = c_user_mem(request.user)
    loc      = None

    if user_mem:
        loc = LocationTL.objects.select_related(
            'municipality', 'administrativepost', 'village', 'aldeia'
        ).filter(membro=user_mem).first()

    # ── Filter berdasarkan role ──
    if group in ['admin', 'staff', 'postu']:
        results  = VotingResult.objects.select_related(
            'voting_place', 'voting_place__village', 'voting_place__aldeia'
        ).all()
        per_suku = (
            VotingPlace.objects
            .annotate(total=Sum('results__total_votes'), jumlah=Count('results'))
            .values('village__name', 'total', 'jumlah')
            .order_by('-total')
        )

    elif group == 'suku':
        if loc and loc.village:
            results  = VotingResult.objects.filter(voting_place__village=loc.village)
            per_suku = (
                VotingPlace.objects.filter(village=loc.village)
                .annotate(total=Sum('results__total_votes'), jumlah=Count('results'))
                .values('aldeia__name', 'total', 'jumlah')
                .order_by('-total')
            )
        else:
            results, per_suku = VotingResult.objects.none(), []

    elif group == 'ald':
        if loc and loc.aldeia:
            results  = VotingResult.objects.filter(voting_place__aldeia=loc.aldeia)
            per_suku = (
                VotingPlace.objects.filter(aldeia=loc.aldeia)
                .annotate(total=Sum('results__total_votes'), jumlah=Count('results'))
                .values('name', 'total', 'jumlah')
                .order_by('-total')
            )
        else:
            results, per_suku = VotingResult.objects.none(), []

    else:
        results, per_suku = VotingResult.objects.none(), []

    total_votes  = results.aggregate(total=Sum('total_votes'))['total'] or 0
    total_input  = results.count()
    per_suku     = list(per_suku)
    chart_labels = json.dumps([
        p.get('village__name') or p.get('aldeia__name') or p.get('name', '') or '-'
        for p in per_suku
    ])
    chart_data   = json.dumps([p.get('total') or 0 for p in per_suku])

    context = {
        'title':        'Dashboard Votasaun',
        'results':      results.order_by('-submitted_at')[:20],
        'per_suku':     per_suku,
        'total_votes':  total_votes,
        'total_input':  total_input,
        'chart_labels': chart_labels,
        'chart_data':   chart_data,
        'group':        group,
        'loc':          loc,
    }
    return render(request, 'votasaun/dashboard.html', context)


@login_required
@allowed_users(allowed_roles=['delegate'])
def voting_input(request):
    status_vote = StatusVote.objects.order_by('-id').first()
    if not status_vote or not status_vote.is_open:
        return render(request, 'votasaun/closed.html', {'title': 'Votasaun Taka'})

    user_mem = c_user_mem(request.user)
    if not user_mem:
        messages.error(request, 'Ita-boot la iha pozisaun membro.')
        return redirect('voting-dashboard')

    loc = LocationTL.objects.select_related(
        'municipality', 'administrativepost', 'village', 'aldeia'
    ).filter(membro=user_mem).first()

    if not loc:
        messages.error(request, 'Lokasaun membro la hetan.')
        return redirect('voting-dashboard')

    if not loc.aldeia:
        messages.error(request, 'Aldeia membro la hetan.')
        return redirect('voting-dashboard')

    # ✅ Otomatis buat VotingPlace jika belum ada
    voting_place, created = VotingPlace.objects.get_or_create(
        aldeia=loc.aldeia,
        defaults={
            'name':               loc.aldeia.name,
            'municipality':       loc.municipality,
            'administrativepost': loc.administrativepost,
            'village':            loc.village,
        }
    )

    # ── Cek sudah input ──
    already = VotingResult.objects.filter(
        membro=user_mem,
        voting_place=voting_place
    ).exists()

    if already:
        return render(request, 'votasaun/already_voted.html', {
            'title':        'Dadus Submete Ona',
            'voting_place': voting_place,
        })

    if request.method == 'POST':
        try:
            result = VotingResult.objects.create(
                membro       = user_mem,
                voting_place = voting_place,
                total_votes  = int(request.POST.get('total_votes', 0)),
                note         = request.POST.get('note', ''),
                photo        = request.FILES.get('photo'),
                latitude     = request.POST.get('latitude') or None,
                longitude    = request.POST.get('longitude') or None,
            )
            for img in request.FILES.getlist('attachments'):
                VotingAttachment.objects.create(
                    voting_result=result,
                    image=img
                )
            messages.success(request, 'Dadus votasaun submete ho susesu!')
            return redirect('voting-success')
        except Exception as e:
            messages.error(request, f'Erru: {str(e)}')

    context = {
        'title':        'Input Dadus Votasaun',
        'voting_place': voting_place,
        'loc':          loc,
        'created':      created, 
    }
    return render(request, 'votasaun/input.html', context)


@login_required
@allowed_users(allowed_roles=['staff', 'postu', 'admin'])
def voting_toggle(request):
    if request.method != "POST":
        return JsonResponse({'success': False, 'message': 'Method la diizina'}, status=405)
    last_vote = StatusVote.objects.order_by('-id').first()
    if last_vote and last_vote.is_open:
        last_vote.is_open = False
        last_vote.date_close = timezone.now()
        last_vote.save()

        return JsonResponse({
            'success': True,
            'is_open': False,
            'message': 'Votasaun TAKA'
        })

    # JIKA TIDAK ADA / TUTUP → BUAT BARU
    new_vote = StatusVote.objects.create(
        is_open=True,
        date_open=timezone.now()
    )

    return JsonResponse({
        'success': True,
        'is_open': True,
        'message': 'Votasaun LOKE foun'
    })

@login_required
def voting_success(request):
    return render(request, 'votasaun/success.html', {'title': 'Submete Ho Susesu'})


@login_required
def voting_realtime_api(request):
    group    = request.user.groups.all()[0].name
    user_mem = c_user_mem(request.user)
    loc      = None
    if user_mem:
        loc = LocationTL.objects.filter(membro=user_mem).first()

    if group in ['admin', 'staff', 'postu']:
        qs = VotingResult.objects.all()
    elif group == 'suku' and loc and loc.village:
        qs = VotingResult.objects.filter(voting_place__village=loc.village)
    elif group == 'ald' and loc and loc.aldeia:
        qs = VotingResult.objects.filter(voting_place__aldeia=loc.aldeia)
    else:
        qs = VotingResult.objects.none()

    total    = qs.aggregate(total=Sum('total_votes'))['total'] or 0
    count    = qs.count()
    per_suku = list(
        qs.values('voting_place__village__name')
        .annotate(total=Sum('total_votes'))
        .order_by('-total')
    )
    return JsonResponse({
        'total_votes': total,
        'total_input': count,
        'per_suku':    per_suku,
        'timestamp':   timezone.now().strftime('%H:%M:%S'),
    })
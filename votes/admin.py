from django.contrib import admin
from .models import StatusVote, VotingPlace, VotingResult, VotingAttachment

@admin.register(VotingPlace)
class VotingPlaceAdmin(admin.ModelAdmin):
    list_display = ('name', 'municipality', 'administrativepost', 'village', 'aldeia', 'code')
    search_fields = ('name', 'village__name', 'aldeia__name')
    list_filter = ('municipality', 'village')

@admin.register(StatusVote)
class StatusVoteAdmin(admin.ModelAdmin):
    list_display = ('is_open', 'date_open', 'date_close')

@admin.register(VotingResult)
class VotingResultAdmin(admin.ModelAdmin):
    list_display = ('membro', 'voting_place', 'total_votes', 'submitted_at')
    search_fields = ('membro__name', 'voting_place__name')

@admin.register(VotingAttachment)
class VotingAttachmentAdmin(admin.ModelAdmin):
    list_display = ('voting_result',)
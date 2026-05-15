from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Sum, Count

from .models import PV, Candidate
from .serializers import PVSerializer, CandidateSerializer
from .blockchain_service import BlockchainService
from users.permissions import IsPresident, IsAdmin

class CandidateViewSet(viewsets.ModelViewSet):
    """CRUD pour les Candidats (Admin uniquement pour modifications)."""
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'toggle_active']:
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]

    @action(detail=False, methods=['get'], url_path='active')
    def active(self, request):
        """Récupère uniquement les candidats actifs."""
        active_candidates = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(active_candidates, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        candidate = self.get_object()
        candidate.is_active = not candidate.is_active
        candidate.save()
        status_str = "activé" if candidate.is_active else "désactivé"
        return Response({"detail": f"Candidat {status_str}."}, status=status.HTTP_200_OK)


class PVViewSet(viewsets.ModelViewSet):
    serializer_class = PVSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return PV.objects.all()
        if user.role == 'PRESIDENT':
            return PV.objects.filter(agent__created_by=user)
        if user.role == 'AGENT':
            return PV.objects.filter(agent=user)
        return PV.objects.none()

    def perform_create(self, serializer):
        instance = serializer.save(agent=self.request.user)
        file_hash = instance.generate_file_hash()
        instance.hash_pv = file_hash
        try:
            blockchain = BlockchainService()
            tx_hash = blockchain.store_hash_on_blockchain(file_hash)
            instance.transaction_hash = tx_hash
        except Exception:
            pass
        instance.save()

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsPresident], url_path='validate')
    def validate_pv(self, request, pk=None):
        pv = self.get_object()
        pv.status = 'VALIDE'
        pv.save()
        return Response({"detail": "PV validé avec succès.", "status": pv.status}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsPresident], url_path='reject')
    def reject_pv(self, request, pk=None):
        pv = self.get_object()
        motif = request.data.get('motif')
        if not motif:
            return Response({"detail": "Un motif de rejet est obligatoire."}, status=status.HTTP_400_BAD_REQUEST)
        pv.status = 'REJETE'
        pv.motif_rejet = motif
        pv.save()
        return Response({"detail": "PV rejeté avec succès.", "status": pv.status, "motif_rejet": pv.motif_rejet}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, IsAdmin], url_path='rejected')
    def rejected_list(self, request):
        queryset = PV.objects.filter(status='REJETE')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class DashboardViewSet(viewsets.ViewSet):
    """Point d'entrée pour les agrégations du Dashboard (accès public)."""
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        valid_pvs = PV.objects.filter(status='VALIDE')
        totals = valid_pvs.aggregate(
            total_inscrits=Sum('nombre_inscrits') or 0,
            total_votants=Sum('nombre_votants') or 0,
            total_nuls=Sum('bulletins_nuls') or 0,
            total_exprimes=Sum('suffrages_exprimes') or 0
        )
        participation_rate = 0
        if totals['total_inscrits'] > 0:
            participation_rate = round((totals['total_votants'] / totals['total_inscrits']) * 100, 2)
        results_nationaux = {}
        for pv in valid_pvs.only('resultats'):
            for cand, voices in pv.resultats.items():
                results_nationaux[cand] = results_nationaux.get(cand, 0) + voices
        return Response({
            "total_inscrits": totals['total_inscrits'],
            "total_votants": totals['total_votants'],
            "participation_rate": participation_rate,
            "bulletins_nuls": totals['total_nuls'],
            "suffrages_exprimes": totals['total_exprimes'],
            "results_nationaux": results_nationaux,
            "pv_count": valid_pvs.count()
        })

    @action(detail=False, methods=['get'], url_path='map')
    def map_data(self, request):
        """
        Données cartographiques par région.
        - Sans paramètre : retourne toutes les régions ayant des PVs validés.
        - Avec ?region=<nom> : retourne les données uniquement pour cette région,
          ou un objet vide si elle n'a pas de PVs validés.
        """
        valid_pvs = PV.objects.filter(status='VALIDE')
        region_filter = request.query_params.get('region', None)

        def build_region_data(region_name):
            pvs_region = valid_pvs.filter(region=region_name)
            region_results = {}
            total_inscrits = 0
            total_votants = 0
            total_exprimes = 0

            for pv in pvs_region:
                total_inscrits += pv.nombre_inscrits or 0
                total_votants += pv.nombre_votants or 0
                total_exprimes += pv.suffrages_exprimes or 0
                for cand, voices in pv.resultats.items():
                    region_results[cand] = region_results.get(cand, 0) + voices

            winner = None
            if region_results:
                max_votes = max(region_results.values())
                if max_votes > 0:
                    winners = [c for c, v in region_results.items() if v == max_votes]
                    if len(winners) > 1:
                        winner = f"Égalité ({', '.join(winners)})"
                    else:
                        winner = winners[0]
            
            participation = round((total_votants / total_inscrits) * 100, 2) if total_inscrits > 0 else 0
            pv_count = pvs_region.count()

            return {
                "region": region_name,
                "has_data": pv_count > 0,
                "participation_rate": participation,
                "total_votes": total_exprimes,
                "winner": winner,
                "resultats": region_results,
                "pv_count": pv_count,
            }

        # ── Mode région spécifique (/api/dashboard/map/?region=Kayes)
        if region_filter:
            return Response(build_region_data(region_filter))

        # ── Mode liste : toutes les régions avec des données validées
        regions = valid_pvs.values_list('region', flat=True).distinct()
        return Response([build_region_data(r) for r in regions])


    @action(detail=False, methods=['get'], url_path='candidates')
    def candidates_ranking(self, request):
        valid_pvs = PV.objects.filter(status='VALIDE')
        results_nationaux = {}
        for pv in valid_pvs.only('resultats'):
            for cand, voices in pv.resultats.items():
                results_nationaux[cand] = results_nationaux.get(cand, 0) + voices
        total_exprimes = valid_pvs.aggregate(Sum('suffrages_exprimes'))['suffrages_exprimes__sum'] or 0

        # Build a lookup for candidate photos {nom_complet: photo_url}
        candidate_photo_map = {}
        for c in Candidate.objects.filter(nom_complet__in=results_nationaux.keys()).only('nom_complet', 'photo'):
            if c.photo:
                photo_url = request.build_absolute_uri(c.photo.url)
            else:
                photo_url = None
            candidate_photo_map[c.nom_complet] = photo_url

        ranking = []
        for cand, voices in results_nationaux.items():
            ranking.append({
                "name": cand,
                "voices": voices,
                "percentage": round((voices / total_exprimes) * 100, 2) if total_exprimes > 0 else 0,
                "photo": candidate_photo_map.get(cand)
            })
        ranking.sort(key=lambda x: x['voices'], reverse=True)
        return Response(ranking)

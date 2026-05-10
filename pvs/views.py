from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import PV, Candidate
from .serializers import PVSerializer, CandidateSerializer
from .blockchain_service import BlockchainService
from users.permissions import IsPresident, IsAdmin

class CandidateViewSet(viewsets.ModelViewSet):
    """CRUD pour les Candidats (Admin uniquement pour modifications)."""
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    permission_classes = [IsAuthenticated]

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
        # 1. Sauvegarde initiale avec l'agent connecté
        instance = serializer.save(agent=self.request.user)
        
        # 2. Génération du hash du fichier
        file_hash = instance.generate_file_hash()
        instance.hash_pv = file_hash
        
        # 3. Envoi vers la blockchain
        try:
            blockchain = BlockchainService()
            tx_hash = blockchain.store_hash_on_blockchain(file_hash)
            instance.transaction_hash = tx_hash
        except Exception:
            pass
        
        # 4. Sauvegarde finale avec les infos blockchain
        instance.save()

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsPresident], url_path='validate')
    def validate_pv(self, request, pk=None):
        pv = self.get_object()
        pv.status = 'VALIDE'
        pv.save()
        return Response({"detail": "PV validé avec succès.", "status": pv.status}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsPresident], url_path='reject')
    def reject_pv(self, request, pk=None):
        """Action pour rejeter un PV."""
        pv = self.get_object()
        pv.status = 'REJETE'
        pv.save()
        return Response({"detail": "PV rejeté avec succès.", "status": pv.status}, status=status.HTTP_200_OK)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

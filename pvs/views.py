from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import PV
from .serializers import PVSerializer
from .blockchain_service import BlockchainService

from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

class PVViewSet(viewsets.ModelViewSet):
    queryset = PV.objects.all()
    serializer_class = PVSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def perform_create(self, serializer):
        # 1. Sauvegarde initiale pour avoir accès au fichier
        instance = serializer.save()
        
        # 2. Génération du hash du fichier
        file_hash = instance.generate_file_hash()
        instance.hash_pv = file_hash
        
        # 3. Envoi vers la blockchain
        blockchain = BlockchainService()
        tx_hash = blockchain.store_hash_on_blockchain(file_hash)
        instance.transaction_hash = tx_hash
        
        # 4. Sauvegarde finale avec les infos blockchain
        instance.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

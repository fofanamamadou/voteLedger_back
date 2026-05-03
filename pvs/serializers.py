from rest_framework import serializers
from .models import PV

class PVSerializer(serializers.ModelSerializer):
    heure_ouverture = serializers.TimeField(format='%H:%M')
    heure_fermeture = serializers.TimeField(format='%H:%M')

    class Meta:
        model = PV
        fields = '__all__'
        read_only_fields = ('hash_pv', 'transaction_hash', 'suffrages_exprimes')

    def validate(self, data):
        """Validation personnalisée."""
        # Parsing des résultats si c'est une chaîne (cas du multipart/form-data)
        resultats = data.get('resultats')
        if isinstance(resultats, str):
            import json
            try:
                data['resultats'] = json.loads(resultats)
            except json.JSONDecodeError:
                raise serializers.ValidationError({"resultats": "Format JSON invalide."})

        # Calcul auto des suffrages exprimés
        nombre_votants = data.get('nombre_votants')
        bulletins_nuls = data.get('bulletins_nuls')
        
        if nombre_votants is not None and bulletins_nuls is not None:
            if bulletins_nuls > nombre_votants:
                raise serializers.ValidationError("Le nombre de bulletins nuls ne peut pas dépasser le nombre de votants.")
            data['suffrages_exprimes'] = nombre_votants - bulletins_nuls
        
        # Validation de la somme des voix
        resultats = data.get('resultats', {})
        total_voix = sum(resultats.values())
        suffrages_exprimes = data.get('suffrages_exprimes')
        
        if suffrages_exprimes is not None and total_voix != suffrages_exprimes:
            raise serializers.ValidationError(
                f"La somme des voix ({total_voix}) doit être égale aux suffrages exprimés ({suffrages_exprimes})."
            )
            
        return data

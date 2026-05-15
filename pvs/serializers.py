from rest_framework import serializers
from .models import PV, Candidate

class CandidateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = ('id', 'nom_complet', 'photo', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')


class PVSerializer(serializers.ModelSerializer):
    heure_ouverture = serializers.TimeField(format='%H:%M')
    heure_fermeture = serializers.TimeField(format='%H:%M')

    class Meta:
        model = PV
        fields = '__all__'
        read_only_fields = ('hash_pv', 'transaction_hash', 'suffrages_exprimes', 'status', 'agent', 'bureau_vote', 'motif_rejet')

    def validate(self, data):
        """Validation personnalisée."""
        user = self.context['request'].user
        
        # Attribution automatique du bureau de vote de l'agent
        if user and user.role == 'AGENT' and user.bureau_vote:
            data['bureau_vote'] = user.bureau_vote
        elif not data.get('bureau_vote'):
            pass 

        # Parsing des résultats si c'est une chaîne (cas du multipart/form-data)
        resultats = data.get('resultats')
        if isinstance(resultats, str):
            import json
            try:
                resultats = json.loads(resultats)
                data['resultats'] = resultats
            except json.JSONDecodeError:
                raise serializers.ValidationError({"resultats": "Format JSON invalide."})

        if resultats is not None and not isinstance(resultats, dict):
             raise serializers.ValidationError({"resultats": "Doit être un dictionnaire de type {'Candidat': Voix}."})

        if resultats:
            # Validation par rapport à la liste des candidats actifs
            active_candidates = set(Candidate.objects.filter(is_active=True).values_list('nom_complet', flat=True))
            provided_candidates = set(resultats.keys())
            
            # S'assurer que tous les candidats fournis sont actifs
            invalid_candidates = provided_candidates - active_candidates
            if invalid_candidates:
                raise serializers.ValidationError({"resultats": f"Candidats invalides ou inactifs : {', '.join(invalid_candidates)}"})

            # Validation de la somme des voix
            total_voix = sum(resultats.values())
            suffrages_exprimes = data.get('suffrages_exprimes')
            
            if suffrages_exprimes is not None and total_voix != suffrages_exprimes:
                raise serializers.ValidationError(
                    f"La somme des voix ({total_voix}) doit être égale aux suffrages exprimés ({suffrages_exprimes})."
                )

        # Calcul auto des suffrages exprimés
        nombre_votants = data.get('nombre_votants')
        bulletins_nuls = data.get('bulletins_nuls')
        
        if nombre_votants is not None and bulletins_nuls is not None:
            if bulletins_nuls > nombre_votants:
                raise serializers.ValidationError("Le nombre de bulletins nuls ne peut pas dépasser le nombre de votants.")
            data['suffrages_exprimes'] = nombre_votants - bulletins_nuls
            
        return data

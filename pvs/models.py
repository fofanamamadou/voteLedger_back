from django.db import models
import hashlib

class PV(models.Model):
    numero_pv = models.CharField(max_length=100, unique=True, verbose_name="Numéro PV")
    bureau_vote = models.CharField(max_length=255, verbose_name="Bureau de vote")
    commune = models.CharField(max_length=255)
    region = models.CharField(max_length=255)
    date_vote = models.DateField()
    heure_ouverture = models.TimeField()
    heure_fermeture = models.TimeField()
    
    # Statistiques
    nombre_inscrits = models.PositiveIntegerField()
    nombre_votants = models.PositiveIntegerField()
    bulletins_nuls = models.PositiveIntegerField()
    suffrages_exprimes = models.PositiveIntegerField()
    
    # Résultats candidats
    resultats = models.JSONField(default=dict, help_text="Format: {'Candidat A': 120, 'Candidat B': 80}")
    
    # Fichier et Blockchain
    fichier_pv = models.FileField(upload_to='pvs/%Y/%m/%d/')
    hash_pv = models.CharField(max_length=64, blank=True, null=True)
    transaction_hash = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"PV {self.numero_pv} - {self.bureau_vote}"

    def generate_file_hash(self):
        """Génère le hash SHA256 du fichier PV."""
        if not self.fichier_pv:
            return None
        
        sha256_hash = hashlib.sha256()
        for chunk in self.fichier_pv.chunks():
            sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    class Meta:
        verbose_name = "Procès-verbal"
        verbose_name_plural = "Procès-verbaux"
        ordering = ['-created_at']

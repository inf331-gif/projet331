# Definition du modele de CNN

# Avec Pytorch
import torch
import torch.nn
import torch.nn.functional as F

from app.config import settings

CHANNELS = settings.CHANNELS
TAILLE_IMAGE = settings.TAILLE_IMAGE


class Model_CNN(torch.nn.Module):
    
    def __init__(self):
        super().__init__()
        
        # Couche CONV 1
        self.conv1 = torch.nn.Conv2d(in_channels=CHANNELS, out_channels=32, kernel_size=3, padding='same')
        self.batchnorm1 = torch.nn.BatchNorm2d(num_features=32)
        self.pooling1 = torch.nn.MaxPool2d(kernel_size=2, stride=2)
        self.dropout1 = torch.nn.Dropout(p=0.25)
        
        
        # Couche CONV 2
        self.conv2 = torch.nn.Conv2d(in_channels=32, out_channels=64, kernel_size=3, padding='same')
        self.batchnorm2 = torch.nn.BatchNorm2d(num_features=64)
        self.pooling2 = torch.nn.MaxPool2d(kernel_size=2, stride=2)
        self.dropout2 = torch.nn.Dropout(p=0.25)
        
        # Couche CONV 3
        self.conv3 = torch.nn.Conv2d(in_channels=64, out_channels=128, kernel_size=3, padding='same')
        self.batchnorm3 = torch.nn.BatchNorm2d(num_features=128)
        self.pooling3 = torch.nn.MaxPool2d(kernel_size=2, stride=2)
        self.dropout3 = torch.nn.Dropout(p=0.3)
        
        self.fc1 = torch.nn.Linear(in_features=8192, out_features=256)
        self.dropout_fc1 = torch.nn.Dropout(p=0.5)
        
        self.fc2 = torch.nn.Linear(in_features=256, out_features=128)
        self.dropout_fc2 = torch.nn.Dropout(p=0.3)
        
        
        self.output_layer = torch.nn.Linear(in_features=128, out_features=2)
        
    def forward(self, x):
        
        # Passage a travers le bloc CONV1
        x = self.conv1(x)
        x = self.batchnorm1(x)
        x = F.relu(x)
        x = self.pooling1(x)
        x = self.dropout1(x)
        
        # Passage a travers le bloc CONV2
        x = self.conv2(x)
        x = self.batchnorm2(x)
        x = F.relu(x)
        x = self.pooling2(x)
        x = self.dropout2(x)
        
        # Passage a travers le bloc CONV3
        x = self.conv3(x)
        x = self.batchnorm3(x)
        x = F.relu(x)
        x = self.pooling3(x)
        x = self.dropout3(x)
        
        # Aplatissement
        x = x.view(x.size(0), -1)
        
        x = self.fc1(x)
        x = F.relu(x)
        x = self.dropout_fc1(x)
        
        x = self.fc2(x)
        x = F.relu(x)
        x = self.dropout_fc2(x)
        
        x = self.output_layer(x)
        
        return x
    
    

if __name__ == "__main__":

    class MockSettings:
        CHANNELS = 3 # Ou 1 si tes images sont en niveaux de gris
        TAILLE_IMAGE = 64 # Ou 32 selon ton choix
    settings = MockSettings()

    CHANNELS = settings.CHANNELS
    TAILLE_IMAGE = settings.TAILLE_IMAGE

    # 1. Instancie ton modèle
    model = Model_CNN()

    # 2. Crée un tenseur d'entrée fictif (dummy_input)
    #    - batch_size=1 est suffisant pour vérifier les dimensions.
    #    - CHANNELS, TAILLE_IMAGE, TAILLE_IMAGE doivent correspondre à l'input_shape attendu par conv1.
    dummy_input = torch.randn(1, CHANNELS, TAILLE_IMAGE, TAILLE_IMAGE)
    print(f"Forme du tenseur d'entrée fictif : {dummy_input.shape}")

    # 3. Fais passer le tenseur à travers le modèle (le "forward pass")
    #    - model.eval() : Met le modèle en mode évaluation. Ceci est crucial car cela désactive le Dropout
    #                    et la Batch Normalization se comporte différemment (utilise les statistiques moyennes).
    #                    On fait ça pour avoir des résultats déterministes et éviter les effets aléatoires du dropout.
    #    - torch.no_grad() : Indique à PyTorch de ne pas calculer les gradients.
    #                        Ceci est important car on ne fait pas d'entraînement ici, juste un test,
    #                        donc on économise de la mémoire et du temps de calcul.
    model.eval()
    with torch.no_grad():
        # Appelle la méthode forward de ton modèle
        output_after_flatten = model(dummy_input)

    # 4. Affiche la forme de la sortie après l'aplatissement
    #    C'est cette forme qui te donnera la taille du `in_features` pour ta première couche Dense.
    print(f"Forme de la sortie après l'aplatissement: {output_after_flatten.shape}")
    
    # La taille de la première couche Dense est la deuxième dimension de la sortie aplatie
    input_features_for_fc1 = output_after_flatten.size(1)
    print(f"Input features pour la première couche Dense (fc1): {input_features_for_fc1}")

    # 5. Affiche la structure du modèle (optionnel, mais utile)
    print("\n" + "="*50 + "\n")
    print("Structure du modèle (blocs Conv + Flatten) :")
    print(model)
    
    # Utilisation de torchinfo pour un résumé détaillé (recommandé !)
    try:
        from torchinfo import summary
        print("\n" + "="*50 + "\n")
        print("Résumé détaillé avec torchinfo :")
        # Remplace (1, CHANNELS, TAILLE_IMAGE, TAILLE_IMAGE) par ta forme d'entrée
        summary(model, input_size=(1, CHANNELS, TAILLE_IMAGE, TAILLE_IMAGE))
    except ImportError:
        print("\nInstalle 'torchinfo' (pip install torchinfo) pour un résumé détaillé du modèle.")
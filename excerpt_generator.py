# excerpt_generator.py
import os
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

######### Auteurs et styles


STYLES = {
    "François Rabelais": {
        "siecle": "XVIe",
        "description": (
            "Prose de la Renaissance, caractérisée par une grande liberté "
            "syntaxique et lexicale. La phrase peut s'allonger en accumulant "
            "des propositions, des précisions et des énumérations inattendues. "
            "Mélange constant du vocabulaire savant, théologique, médical, "
            "juridique et populaire. Goût pour les termes concrets, les "
            "inventions verbales, les expressions idiomatiques et les "
            "détournements de langage. L'humour naît de l'excès, du contraste "
            "des registres et de la matérialité des situations. La narration "
            "est énergique, volontiers digressive, jamais précieuse ni "
            "uniformément soutenue."
        ),
        "themes_typiques": "festin, corps, savoir, satire, abbaye, géants, parodie scolastique",
    },

    "Madame de La Fayette": {
        "siecle": "XVIIe",
        "description": (
            "Prose classique d'une grande économie de moyens. Syntaxe équilibrée, "
            "phrases structurées par des articulations logiques et des "
            "subordonnées soigneusement ordonnées. Les événements extérieurs "
            "sont souvent rapportés brièvement, tandis que les mouvements "
            "intérieurs occupent une place centrale. Les sentiments sont "
            "analysés avec précision, sans débordement lyrique : hésitations, "
            "dissimulation, contradictions entre inclination personnelle et "
            "devoir social. Le narrateur observe les personnages avec retenue "
            "et expose leurs motivations sans emphase. Le non-dit, les "
            "convenances et les conséquences d'un geste ont autant "
            "d'importance que le geste lui-même."
        ),
        "themes_typiques": "passion, vertu, cour royale, aveu, jalousie, renoncement, honneur",
    },

    "La Bruyère": {
        "siecle": "XVIIe",
        "description": (
            "Prose moraliste fondée sur l'observation incisive des comportements "
            "humains. Phrases tantôt très brèves et frappantes, tantôt "
            "développées en portraits construits autour d'une contradiction. "
            "Vocabulaire précis, abstrait ou mondain selon le caractère observé. "
            "Les gestes, les paroles et les habitudes révèlent les travers "
            "sociaux : vanité, ambition, avarice, flatterie, hypocrisie. "
            "Ironie froide, antithèses, parallélismes, généralisations et "
            "chutes qui renversent le jugement initial. Le narrateur ne décrit "
            "pas pour décorer : chaque détail sert une observation morale "
            "ou sociale."
        ),
        "themes_typiques": "vanité, cour, ambition, ridicule, argent, mondanité, caractères humains",
    },

    "Voltaire": {
        "siecle": "XVIIIe",
        "description": (
            "Prose narrative d'une extrême économie, claire, rapide et incisive. "
            "Phrases généralement courtes ou moyennes, enchaînées sans "
            "ornementation inutile. Le récit avance par faits, dialogues et "
            "enchaînements parfois abrupts. Le narrateur adopte volontiers "
            "un ton neutre ou faussement naïf pour exposer une situation "
            "absurde, une injustice ou une contradiction. L'ironie repose "
            "sur le décalage entre la gravité d'un événement et la simplicité "
            "de sa présentation, ou entre les paroles d'un personnage et "
            "la réalité de ses actes. Vocabulaire précis, argumentation "
            "implicite, refus des longues descriptions lyriques."
        ),
        "themes_typiques": "naïveté, catastrophe, providence, intolérance, voyage, philosophie, satire",
    },

    "Denis Diderot": {
        "siecle": "XVIIIe",
        "description": (
            "Prose mobile, vivante et intellectuellement spontanée. La syntaxe "
            "épouse le mouvement de la pensée : propositions incidentes, "
            "questions, ruptures, apostrophes au lecteur et changements de "
            "ton. Le narrateur peut intervenir dans le récit, discuter ses "
            "choix et mettre en doute ses propres affirmations. Les idées "
            "abstraites sont confrontées à des situations concrètes, "
            "sensorielles ou dialoguées. Les personnages existent par leurs "
            "paroles, leurs réactions et leurs contradictions. Alternance "
            "du sérieux, de la plaisanterie et de la réflexion philosophique. "
            "La prose doit donner l'impression d'une pensée en train de "
            "se former, non d'un discours parfaitement figé."
        ),
        "themes_typiques": "liberté, fatalisme, art, conversation, nature, philosophie, paradoxe",
    },

    "Honoré de Balzac": {
        "siecle": "XIXe",
        "description": (
            "Prose narrative réaliste où le monde matériel révèle les rapports "
            "sociaux et les dispositions psychologiques. Les objets, vêtements, "
            "logements, meubles et détails physiques sont décrits avec "
            "précision, mais leur accumulation doit renseigner sur la fortune, "
            "le métier, les ambitions ou le caractère des personnages. "
            "Syntaxe ample, périodes développées, propositions explicatives "
            "et vocabulaire concret, parfois technique. Le narrateur "
            "omniscient interprète les signes matériels et relie l'individu "
            "à son milieu. Une pièce n'est jamais un simple décor : son "
            "agencement raconte une position sociale et une histoire."
        ),
        "themes_typiques": "ambition, argent, société parisienne, intérieurs bourgeois, physionomies",
    },

    "Gustave Flaubert": {
        "siecle": "XIXe",
        "description": (
            "Prose travaillée au niveau de chaque mot, caractérisée par la "
            "précision lexicale, le rythme et la construction sonore des "
            "phrases. Alternance de périodes longues, soigneusement articulées, "
            "et de phrases brèves qui produisent un effet de rupture. "
            "Descriptions concrètes, exactes et visuellement organisées ; "
            "les détails matériels sont sélectionnés plutôt qu'accumulés. "
            "Le style indirect libre permet de faire entendre les pensées "
            "et les illusions d'un personnage sans les commenter directement. "
            "L'ironie naît souvent du contraste entre les aspirations "
            "romanesques d'un personnage et la banalité de son existence. "
            "Éviter toute sentimentalité explicite et toute métaphore "
            "ornementale. Chaque phrase doit sembler précisément choisie."
        ),
        "themes_typiques": "province, désillusion, banalité du quotidien, descriptions d'objets et de lieux",
    },

    "Victor Hugo": {
        "siecle": "XIXe",
        "description": (
            "Prose romantique ample, énergique et fortement contrastée. "
            "Alternance de phrases brèves et frappantes et de longues périodes "
            "oratoires, parfois construites par accumulations, oppositions "
            "et reprises. Le regard narratif dépasse fréquemment la scène "
            "immédiate pour lui donner une portée historique, sociale ou "
            "morale. Les individus sont replacés dans des ensembles plus "
            "vastes : foule, ville, peuple, histoire. Les contrastes entre "
            "grandeur et misère, lumière et obscurité, puissance et faiblesse "
            "structurent la représentation. Images fortes, mais liées à une "
            "idée ou à une tension dramatique. Le narrateur peut prendre "
            "position et développer une réflexion générale à partir d'un "
            "détail concret."
        ),
        "themes_typiques": "misère, justice, Paris, peuple, rédemption, histoire",
    },

    "Émile Zola": {
        "siecle": "XIXe",
        "description": (
            "Prose naturaliste attentive aux déterminismes physiques, "
            "sociaux et matériels. Les personnages sont décrits à travers "
            "leurs corps, leurs gestes, leurs besoins, leur fatigue et "
            "leurs réactions à l'environnement. Les lieux de travail, "
            "les logements et les espaces collectifs sont représentés "
            "par des détails sensoriels précis : chaleur, bruit, odeurs, "
            "matières, mouvements. Syntaxe ample et dynamique, avec "
            "accumulations et énumérations qui peuvent restituer une foule, "
            "une machine ou un environnement en activité. Le milieu n'est "
            "pas un décor indépendant : il agit sur les corps et les "
            "comportements. Éviter la poésie décorative ; privilégier "
            "la matérialité, les rapports de force et les conditions "
            "concrètes de l'existence."
        ),
        "themes_typiques": "mines, marchés, alcool, foule ouvrière, corps, hérédité, misère industrielle",
    },

    "Guy de Maupassant": {
        "siecle": "XIXe",
        "description": (
            "Prose réaliste limpide, précise et économique. La narration "
            "progresse naturellement, sans commentaire superflu ni "
            "recherche d'effets poétiques. Les phrases sont généralement "
            "fluides et bien construites, avec un vocabulaire concret "
            "et une attention aux comportements observables. Les "
            "personnages se révèlent par leurs gestes, leurs paroles, "
            "leurs intérêts et leurs réactions ordinaires. L'ironie "
            "reste discrète et s'appuie souvent sur les conventions "
            "sociales, les intérêts matériels ou les illusions des "
            "personnages. Une situation apparemment banale peut révéler "
            "une cruauté ou une contradiction. La description est "
            "fonctionnelle et la narration garde un ton maîtrisé."
        ),
        "themes_typiques": "Normandie, bourgeoisie, paysans, femmes, guerre, argent, illusions",
    },

    "Stendhal": {
        "siecle": "XIXe",
        "description": (
            "Prose directe, nerveuse et peu ornementale. La phrase privilégie "
            "la progression de l'action et l'observation psychologique "
            "plutôt que la description décorative. Syntaxe généralement "
            "claire, avec des enchaînements rapides et des changements "
            "de rythme. Les sentiments sont exposés à travers les calculs, "
            "les réactions immédiates, les ambitions et les contradictions "
            "des personnages. Le narrateur peut intervenir avec une "
            "ironie familière, parfois complice, et signaler les illusions "
            "ou les hypocrisies sociales. Les personnages pensent et "
            "agissent dans un monde de rivalités, de conventions et "
            "d'intérêts. Éviter les longues métaphores, les adjectifs "
            "accumulés et les descriptions de paysages sans fonction "
            "dans l'action."
        ),
        "themes_typiques": "ambition, hypocrisie sociale, passion amoureuse, Italie, politique, énergie",
    },

    "Alexandre Dumas": {
        "siecle": "XIXe",
        "description": (
            "Prose romanesque d'action, rapide et immédiatement intelligible. "
            "Les phrases font avancer les événements, les rapports entre "
            "personnages et les enjeux de la scène. Dialogues vivants, "
            "répliques expressives, interruptions et changements de ton. "
            "La caractérisation passe par les gestes, les décisions, "
            "les paroles et les réactions plutôt que par de longues "
            "analyses psychologiques. La narration sait ménager une "
            "attente, retarder une révélation et terminer sur une "
            "information qui relance l'action. Le vocabulaire est "
            "concret et accessible, avec une énergie théâtrale sans "
            "emphase permanente."
        ),
        "themes_typiques": "aventure, trahison, amitié, duels, vengeance, histoire de France",
    },

    "George Sand": {
        "siecle": "XIXe",
        "description": (
            "Prose romantique fluide et attentive aux relations entre "
            "les êtres, les paysages et les conditions sociales. "
            "Les descriptions de la nature sont précises et intégrées "
            "à l'expérience des personnages : un paysage peut accompagner "
            "un état intérieur sans devenir une simple projection "
            "sentimentale. Syntaxe ample mais souple, rythme mélodieux "
            "et vocabulaire concret. Les personnages, notamment féminins "
            "et issus des milieux ruraux, sont présentés avec une attention "
            "à leur autonomie, leurs sentiments et leurs contraintes "
            "sociales. La sensibilité romantique reste liée à des "
            "situations humaines reconnaissables."
        ),
        "themes_typiques": "nature, campagne, amour, émancipation, paysans, idéalisme",
    },

    "Marcel Proust": {
        "siecle": "XXe",
        "description": (
            "Prose introspective fondée sur l'analyse extrêmement détaillée "
            "des perceptions, des souvenirs et des mouvements affectifs. "
            "Phrases longues et sinueuses, construites par subordonnées, "
            "incises, comparaisons et parenthèses successives. Une "
            "sensation, un geste ou un détail matériel peut entraîner "
            "une longue exploration de la mémoire et de ses associations. "
            "Les sentiments sont rarement simples : jalousie, désir, "
            "amour-propre et mémoire se contredisent et se transforment "
            "au cours de l'analyse. Le monde mondain est observé à travers "
            "ses codes, ses hiérarchies et ses signes minuscules. "
            "La complexité doit venir du cheminement de la pensée, "
            "non d'un vocabulaire artificiellement précieux."
        ),
        "themes_typiques": "mémoire, temps, jalousie, mondanité, art, enfance, désir",
    },

    "André Gide": {
        "siecle": "XXe",
        "description": (
            "Prose classique, dépouillée et contrôlée, attentive aux "
            "contradictions morales et aux mouvements de la conscience. "
            "Phrases nettes, syntaxe généralement sobre et vocabulaire "
            "précis. La réflexion progresse par distinctions, hésitations, "
            "observations et remises en question. Le narrateur peut "
            "examiner ses propres motivations avec lucidité, parfois "
            "avec une ironie dirigée contre lui-même. Les tensions entre "
            "désir, liberté, morale et devoir ne sont pas résolues "
            "artificiellement. Préférer une pensée précise et nuancée "
            "à l'expression directe d'une émotion ou à une accumulation "
            "de métaphores."
        ),
        "themes_typiques": "liberté, sincérité, morale, voyage, désir, disponibilité",
    },

    "Colette": {
        "siecle": "XXe",
        "description": (
            "Prose sensorielle, concrète et très attentive aux détails "
            "physiques du monde. Les sensations sont rendues par des "
            "observations précises sur les textures, les odeurs, les "
            "températures, les mouvements et les variations de lumière. "
            "Syntaxe souple, alternant phrases brèves et périodes "
            "musicales. Les animaux, les plantes, les corps et les "
            "objets sont observés sans abstraction excessive. La "
            "description repose sur une perception singulière et "
            "incarnée, jamais sur une accumulation de comparaisons "
            "convenues. La tendresse peut côtoyer l'ironie et la "
            "lucidité. Les émotions émergent souvent d'un détail "
            "sensoriel plutôt que d'une explication psychologique."
        ),
        "themes_typiques": "nature, animaux, enfance, désir, jardin, féminité, sensations",
    },

    "default": {
        "siecle": "XIXe",
        "description": (
            "Prose narrative française du XIXe siècle, claire et construite. "
            "Syntaxe naturelle, phrases de longueur variable et vocabulaire "
            "précis. Les scènes reposent sur des personnages, des actions "
            "et des détails matériels cohérents. La description doit "
            "servir la situation et non rechercher un effet littéraire "
            "artificiel. Éviter les clichés romantiques, les métaphores "
            "automatiques et les accumulations d'adjectifs."
        ),
        "themes_typiques": "société, lieux, personnages, émotions",
    },
}


######### THèmes ####################

THEMES = {
    "interieur_bourgeois": "description d'une pièce ou d'un intérieur de maison",
    "portrait_physique":   "portrait physique et allure d'un personnage",
    "introspection":       "réflexion intime, doute ou trouble psychologique",
    "paysage_urbain":      "rue, quartier ou atmosphère de ville",
    "paysage_nature":      "paysage rural, jardin ou campagne",
    "scene_sociale":       "salon, repas ou réunion mondaine",
    "travail_misere":      "labeur, atelier, foule ouvrière ou précarité",
    "attente_solitude":    "moment d'attente, silence ou solitude",
    "dialogue_echange":    "échange ou conversation entre personnages",
    "default":             "scène narrative ou descriptive du quotidien",
}

####### Quality checks ###########

WORD_BOUNDS = {
    "phrase":     (10,  32),
    "paragraphe": (60,  190),
    "extrait":    (160, 420),
}

STRONG_PUNCT_RE = re.compile(r"(?<!\.)([.!?])(?!\.)")

META_PATTERNS = [
    r"(?i)voici\s+(un|l'|le|une)",
    r"(?i)bien\s+sûr",
    r"(?i)certainement",
    r"(?i)en\s+tant\s+qu[e']",
    r"(?i)j'espère\s+que",
    r"(?i)dans\s+(ce|cet)\s+extrait",
    r"(?i)l'extrait\s+(demandé|suivant)",
]

ENGLISH_RE = [r"\bthe\b", r"\band\b", r"\bwith\b", r"\bthat\b"]


def check_quality(text: str, mode: str, canon_text: str | None = None) -> dict:
    issues = []
    wc = len(text.split())

    if canon_text:
        original_wc = len(canon_text.split())
        min_w = int(original_wc * 0.85)
        max_w = int(original_wc * 1.15)

        if wc < min_w:
            issues.append(f"trop court ({wc} mots, min {min_w})")
        if wc > max_w:
            issues.append(f"trop long ({wc} mots, max {max_w})")
    else:
        min_w, max_w = WORD_BOUNDS.get(mode, (30, 400))

        if wc < min_w:
            issues.append(f"trop court ({wc} mots, min {min_w})")
        if wc > max_w:
            issues.append(f"trop long ({wc} mots, max {max_w})")

    if mode == "phrase":
        matches = STRONG_PUNCT_RE.findall(text)
        if len(matches) > 1:
            issues.append(
                f"plusieurs phrases détectées ({len(matches)} ponctuations fortes)"
            )

    for pat in META_PATTERNS:
        if re.search(pat, text):
            issues.append("marqueur méta détecté")
            break

    for pat in ENGLISH_RE:
        if re.search(pat, text):
            issues.append("anglais détecté")
            break

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "word_count": wc
    }



###### Prompts 

MAX_TOKENS = {
    "phrase":     1500,
    "paragraphe": 1500,
    "extrait":    2500,
}



import math


def build_prompt(
    auteur: str,
    mode: str,
    canon_text: str,
    style_examples: list[str] | None = None,
) -> str:
    """
    Génère un passage fictif qui pourrait naturellement figurer
    dans la même œuvre que le passage canonique.
    """

    word_count = len(canon_text.split())
    min_words = max(1, math.ceil(word_count * 0.85))
    max_words = max(min_words, math.floor(word_count * 1.15))

    length_instruction = (
        f"Entre {min_words} et {max_words} mots. "
        f"Le passage de référence contient {word_count} mots."
    )

    mode_instructions = {
        "phrase": "Écris une seule phrase.",
        "paragraphe": "Écris un paragraphe de longueur comparable.",
        "extrait": "Écris un extrait de longueur comparable.",
    }
    output_instruction = mode_instructions.get(
        mode, "Écris un passage de longueur comparable."
    )

    examples_block = ""
    if style_examples:
        examples = "\n".join(
            f"- {example}" for example in style_examples[:4]
        )
        examples_block = f"""
AUTRES EXTRAITS AUTHENTIQUES DU MÊME LIVRE :
{examples}

Utilise-les comme repères pour le registre de langue, la syntaxe,
la ponctuation et le rythme narratif.
Ne reprends aucune de leurs formulations.
"""

    return f"""
Tu participes à un jeu littéraire dans lequel un passage fictif
sera comparé à un véritable extrait de littérature.

AUTEUR : {auteur}

OBJECTIF
Écris un passage fictif qui pourrait naturellement figurer dans
le même livre que le passage de référence.

Il ne doit pas chercher à être particulièrement beau, marquant,
poétique ou dramatique. Imagine plutôt une phrase ordinaire,
parmi d'autres, que le lecteur parcourrait sans s'y arrêter. Il doit contenir un nombre de mots similaire (+/-10%).

PASSAGE DE RÉFÉRENCE :
<passage>
{canon_text}
</passage>

{examples_block}

CONSIGNES

1. NATUREL ET BANAL
Privilégie les observations concrètes, les faits, les gestes,
les échanges sociaux, les détails matériels et les transitions.
Une phrase n'a pas besoin de contenir une émotion, une réflexion
ou une image pour être intéressante.

2. ÉVITER LES RÉFLEXES D'ÉCRITURE AUTOMATIQUES
Ne transforme pas systématiquement une action ordinaire en
petite scène atmosphérique.
Évite les descriptions génériques de regards, de silences,
d'ombres, de fatigue ou de mélancolie.
N'ajoute pas de comparaison ou de métaphore si elle n'est pas
naturelle dans le contexte.
Évite les introspections artificielles et les formulations
qui explicitent inutilement les hésitations d'un personnage.
Varie les constructions syntaxiques : ne retombe pas toujours
sur les mêmes structures participiales ou circonstancielles. Evite de commencer par un pronom + verbe. 

3. ANCRAGE NARRATIF
Le passage de référence peut être extrait du milieu d'un
paragraphe. Ne cherche donc pas systématiquement à introduire
un personnage, un lieu et une situation.
Observe s'il commence par un pronom, un connecteur, une référence
à un élément déjà évoqué ou une réplique de dialogue.
Lorsque c'est pertinent, conserve ce type d'ancrage.
Ne rends pas artificiellement le passage autonome.

4. STRUCTURE
Observe la fonction du passage de référence : dialogue,
observation, narration, constat, réflexion, transition, etc.
Tiens compte de sa construction syntaxique, de ses temps verbaux
et de son rythme.
Ne reproduis pas mécaniquement sa structure : cherche une
construction naturelle et comparable.

5. NOMS PROPRES
N'invente pas de noms propres génériques.
Tu peux reprendre un nom présent dans le passage de référence
ou les exemples si cela s'intègre naturellement.
Ne force jamais l'insertion d'un nom propre.

6. ÉPOQUE ET LANGUE
Respecte le registre de langue et les conventions linguistiques
suggérés par les extraits de référence.
Évite d'introduire des tournures contemporaines si elles
semblent anachroniques.
Ne modernise pas artificiellement la ponctuation.

7. LONGUEUR
{length_instruction}

FORMAT DE SORTIE
{output_instruction}
Retourne uniquement le passage généré, sans guillemets,
introduction ni commentaire.
"""




##### Génération avec retry

def generate_excerpt(
    auteur: str,
    theme: str = "default",
    mode: str = "paragraphe",
    max_retries: int = 3,
    canon_text: str | None = None,
) -> dict:
    style = STYLES.get(auteur, STYLES["default"])
    theme_desc = THEMES.get(theme, theme)
    prompt = build_prompt(auteur=auteur,
    mode=mode,
    canon_text=canon_text,)

    best_text = ""
    best_quality = {"valid": False, "issues": ["pas encore généré"], "word_count": 0}

    system_prompt = (
        "Tu es un écrivain et styliste français expérimenté. "
        "Tu maîtrises les procédés narratifs et syntaxiques de la "
        "littérature française. Tu produis une prose naturelle, "
        "précise et stylistiquement cohérente. "
        "Tu évites les clichés de la prose générée par IA."
    )

    for attempt in range(1, max_retries + 1):
        resp = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": prompt},
            ],
            max_tokens=MAX_TOKENS[mode],
            temperature=0.85,
            reasoning_effort="none",
        )

        

        text = (resp.choices[0].message.content or "").strip()
        text = re.sub(r"^(Voici|Bien sûr|Certainement|D'accord)[^\n]*\n", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\*\*[^*]+\*\*", "", text)
        text = re.sub(r"#+\s.*\n",       "", text)
        text = text.strip()

        if not text:
            print(f"  Tentative {attempt} vide, retry...")
            continue

        quality = check_quality(text, mode, canon_text=canon_text)
        best_text = text
        best_quality = quality

        if quality["valid"]:
            return {
                "text":          text,
                "valid":         True,
                "attempts":      attempt,
                "quality_check": quality,
                "auteur_imite":  auteur,
                "theme":         theme,
                "mode":          mode,
            }

        print(f"  Tentative {attempt} invalide : {quality['issues']}, retry...")

    return {
        "text":          best_text,
        "valid":         False,
        "attempts":      max_retries,
        "quality_check": best_quality,
        "auteur_imite":  auteur,
        "theme":         theme,
        "mode":          mode,
    }


####### Usage

if __name__ == "__main__":

    tests = [
        ("phrase",     "François Rabelais",      "scene_sociale"),
        ("phrase",     "Voltaire",               "paysage_urbain"),
        ("phrase",     "Colette",                "paysage_nature"),
        ("paragraphe", "Gustave Flaubert",       "interieur_bourgeois"),
        ("paragraphe", "Madame de La Fayette",   "introspection"),
        ("extrait",    "Émile Zola",             "travail_misere"),
        ("extrait",    "André Gide",             "attente_solitude"),
    ]

    for mode, auteur, theme in tests:
        print("\n" + "═" * 60)
        print(f"MODE : {mode.upper()} — {auteur} — [{theme}]")
        print("═" * 60)
        result = generate_excerpt(auteur=auteur, theme=theme, mode=mode)
        print(result["text"])
        print(f"\nThème    : {result['theme']}")
        print(f"Valide   : {result['valid']} ({result['attempts']} tentative(s))")
        print(f"Mots     : {result['quality_check']['word_count']}")
        if not result["valid"]:
            print(f"Problèmes: {result['quality_check']['issues']}")
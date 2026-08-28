# SOLO subreddit realmente utili
ITALIAN_SUBS = [
    "palestra",
    "ItalyFitness",
]

BB_KEYWORDS = [
    "palestra", "allenamento", "massa", "ipertrofia", "scheda",
    "ripetizioni", "serie", "bulk", "cut", "muscolo", "proteine",
    "workout", "gym", "pesi", "forza", "definizione", "natural",
    "powerlifting", "bodybuilding", "fitness", "dieta", "supplementi",
]

# Soglia upvote per subreddit italiani (piccoli, soglia bassa)
MIN_SCORE_IT = 1

# Post massimi per query
MAX_POSTS_PER_QUERY = 25

# Profondità massima albero commenti (0 = solo top-level, 6 = tutto)
MAX_COMMENT_DEPTH = 6

# Lunghezza minima commento in caratteri
MIN_COMMENT_CHARS = 20

# Pausa tra richieste HTTP (secondi)
REQUEST_DELAY = 8.0

# Ordinamento ricerca: "relevance" | "top" | "new" | "comments"
SEARCH_SORT = "top"

# Finestra temporale: "all" | "year" | "month" | "week"
SEARCH_TIME = "all"

# Cartella output
OUTPUT_DIR = "output_js"

# User-Agent
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
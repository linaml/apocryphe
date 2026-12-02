import { useState, useCallback, useRef, useEffect } from 'react';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

type RoundResponse = {
  roundId: string;
  left: string;
  right: string;
};

type VerifyResponse = {
  correct: boolean;
  realSide: 'left' | 'right';
  source: { author: string; title: string; year: number };
};

type AnswerState = {
  correct: boolean;
  realSide: 'left' | 'right';
  source: { author: string; title: string; year: number };
};

type Screen = 'cover' | 'game' | 'disclaimer' | 'final';
type Phase = 'loading' | 'reading' | 'validating' | 'answer';

const ROUNDS_PER_SET = 5;
const ROMAN = ['I', 'II', 'III', 'IV', 'V'];
const ROMAN_OVER_V = ['1/5', '2/5', '3/5', '4/5', '5/5'];
const LOADING_THRESHOLD_MS = 250;

const SCORE_LINES: Record<number, string[]> = {
  0: [
    "Aucune bonne réponse cette fois. L'IA a eu le dessus sur toute la série.",
    "0 sur 5 : manche blanche. La machine n'a pas laissé passer grand-chose.",
    "Pas une seule bonne réponse. Il reste de la marge pour la prochaine série.",
  ],
  1: [
    "Une seule bonne réponse sur cinq. La série a été difficile.",
    "1 sur 5 : un point marqué, quatre manqués. C'est un début.",
    "Une bonne réponse sur cinq. La prochaine série sera peut-être plus clémente.",
  ],
  2: [
    "Deux bonnes réponses sur cinq. La moitié n'est pas encore atteinte.",
    "2 sur 5 : quelques bonnes intuitions, mais l'IA a souvent convaincu.",
    "Deux points sur cinq. Le texte apocryphe a trompé plus d'une fois.",
  ],
  3: [
    "Trois bonnes réponses sur cinq. La moyenne est là, tout juste.",
    "3 sur 5 : série plutôt réussie. L'œil commence à se former.",
    "Trois points sur cinq. La majorité des phrases authentiques a été trouvée.",
  ],
  4: [
    "Quatre bonnes réponses sur cinq. Presque sans faute.",
    "4 sur 5 : une seule erreur sur la série. L'IA a failli passer inaperçue.",
    "Très bon score. Un seul passage apocryphe a réussi à tromper.",
  ],
  5: [
    "Sans-faute : cinq sur cinq. Toutes les phrases authentiques ont été reconnues.",
    "5 sur 5 : score parfait. L'IA n'a pas réussi à passer pour un auteur.",
    "Cinq sur cinq. Chaque phrase apocryphe a été démasquée.",
  ],
};

function randomLine(score: number): string {
  const lines = SCORE_LINES[score] ?? SCORE_LINES[0];
  return lines[Math.floor(Math.random() * lines.length)];
}

// ---------------------------------------------------------------------------
// Session storage helpers
// ---------------------------------------------------------------------------

const SESSION_KEY = 'apocryphe_played';

function getPlayed(): string[] {
  try {
    return JSON.parse(sessionStorage.getItem(SESSION_KEY) ?? '[]');
  } catch {
    return [];
  }
}

function addPlayed(roundId: string) {
  const played = getPlayed();
  played.push(roundId);
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(played));
}

// ---------------------------------------------------------------------------
// API helpers
// ---------------------------------------------------------------------------

const BASE = '';

async function fetchRound(): Promise<RoundResponse> {
  const played = getPlayed();
  const exclude = played.join(',');
  const url = `${BASE}/api/round${exclude ? `?exclude=${exclude}` : ''}`;
  const res = await fetch(url, { cache: 'no-store' });
  if (!res.ok) throw new Error(`Erreur serveur : ${res.status}`);
  return res.json();
}

async function postVerify(roundId: string, choice: 'left' | 'right'): Promise<VerifyResponse> {
  const res = await fetch(`${BASE}/api/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ roundId, choice }),
  });
  if (!res.ok) throw new Error(`Erreur serveur : ${res.status}`);
  return res.json();
}

// ---------------------------------------------------------------------------
// Cover
// ---------------------------------------------------------------------------

function Cover({ onStart, onDisclaimer }: { onStart: () => void; onDisclaimer: () => void }) {
  return (
    <main className="cover-stage">
      <article className="book-cover">
        <div className="book-cover__frame">
          <header>
            <p className="cover-author">APOCRYPHE</p>
            <h1>IA OU<br />CANON LITTÉRAIRE</h1>
          </header>

          <p className="cover-copy">
            DEUX PHRASES.<br />
            UNE SEULE APPARTIENT<br />
            À LA LITTÉRATURE FRANÇAISE.<br />
            À VOUS DE LA RECONNAÎTRE.
          </p>

          <button className="cover-start" type="button" onClick={onStart}>
            START
          </button>

          <button className="publisher-link" type="button" onClick={onDisclaimer}>
            À propos
          </button>
        </div>
      </article>
    </main>
  );
}

// ---------------------------------------------------------------------------
// Disclaimer
// ---------------------------------------------------------------------------

function Disclaimer({ onBack }: { onBack: () => void }) {
  const [aiAnswer, setAiAnswer] = useState<'yes' | 'no' | null>(null);

  return (
    <main className="cover-stage">
      <div className="about-stack">
        <article className="book-cover about-cover">
          <div className="book-cover__frame about-cover__frame">
            <header>
              <p className="cover-author">APOCRYPHE</p>
              <h1>À propos</h1>
            </header>

            <div className="about-copy">
              <section>
                <h2>Le jeu. </h2>
                <p>
                  Apocryphe confronte une phrase issue de la littérature française à une phrase produite par une
                  intelligence artificielle. Une phrase isolée donne peu de contexte : la frontière est parfois
                  ténue. Le modèle utilisé a cependant ses limites et ne sait pas reproduire avec la même justesse
                  la plume de tous les auteurs.
                </p>
              </section>

              <section>
                <h2>Utilisation de l'IA. </h2>
                <p>
                  Les textes apocryphes sont générés à l'aide d'un modèle de langage. Aucune donnée utilisateur
                  n'est enregistrée ni utilisée à des fins d'entraînement.
                </p>
              </section>

              <section>
                <h2>Note. </h2>
                <p>
                  Le jeu peut encore contenir des erreurs, notamment lorsqu'une phrase humaine est mal découpée et
                  laisse deviner sa source. Pour signaler un problème&nbsp;:{' '}
                  <a href="mailto:lina.mnemoi@gmail.com">lina.mnemoi@gmail.com</a>.
                </p>
              </section>
            </div>

            <button className="about-return" type="button" onClick={onBack}>
              Retour
            </button>
          </div>
        </article>

        <div className="about-quiz">
          <p>Ce texte a-t-il été généré par IA&nbsp;?</p>
          <div>
            <button type="button" onClick={() => setAiAnswer('yes')}>Oui</button>
            <button type="button" onClick={() => setAiAnswer('no')}>Non</button>
          </div>
          <p className="about-quiz__answer" aria-live="polite">
            {aiAnswer === 'yes' && 'Oui, bien vu.'}
            {aiAnswer === 'no' && 'Si, sa rédaction a été assistée par IA.'}
          </p>
        </div>
      </div>
    </main>
  );
}

// ---------------------------------------------------------------------------
// BookPage
// ---------------------------------------------------------------------------

type PageProps = {
  side: 'left' | 'right';
  text: string;
  selected: boolean;
  phase: Phase;
  answer: AnswerState | null;
  onSelect: () => void;
  roundIndex: number;
};

function BookPage({ side, text, selected, phase, answer, onSelect, roundIndex }: PageProps) {
  const revealed = phase === 'answer' && answer !== null;
  const isReal = revealed && answer.realSide === side;
  const isWrong = revealed && selected && !isReal;

  const roman = ROMAN[roundIndex] ?? 'I';
  const isFirst = roundIndex === 0;

  return (
    <button
      type="button"
      className={`book-page book-page--${side} ${selected ? 'book-page--selected' : ''} ${isReal ? 'book-page--authentic' : ''} ${isWrong ? 'book-page--wrong' : ''}`}
      onPointerUp={onSelect}
      disabled={phase !== 'reading'}
      aria-pressed={selected}
    >
      {side === 'left' ? (
        <span className="chapter-title">
          <b>{roman}</b>
          <strong>
            {isFirst ? (
              <>SÉLECTIONNEZ LA PHRASE AUTHENTIQUE<br /><em className="manche-label">MANCHE DE CINQ</em></>
            ) : (
              'SÉLECTIONNEZ LA PHRASE AUTHENTIQUE'
            )}
          </strong>
        </span>
      ) : (
        <span className="chapter-title chapter-title--empty" aria-hidden="true" />
      )}

      <span className="passage">{text}</span>

      <span className="page-note">
        {revealed ? (
          isReal ? (
            <>
              <b>{answer.source.author}</b>
              <span><i>{answer.source.title}</i>, {answer.source.year}</span>
            </>
          ) : (
            <>
              <b>Apocryphe</b>
              <span>Texte généré par intelligence artificielle</span>
            </>
          )
        ) : null}
      </span>
    </button>
  );
}

// ---------------------------------------------------------------------------
// Game
// ---------------------------------------------------------------------------

type GameProps = {
  round: RoundResponse | null;
  phase: Phase;
  selected: 'left' | 'right' | null;
  answer: AnswerState | null;
  score: number;
  error: string | null;
  showLoading: boolean;
  roundIndex: number;
  onSelect: (side: 'left' | 'right') => void;
  onValidate: () => void;
  onNext: () => void;
  onShowFinal: () => void;
  onHome: () => void;
};

function Game({
  round, phase, selected, answer,
  score, error, showLoading,
  roundIndex,
  onSelect, onValidate, onNext, onShowFinal, onHome,
}: GameProps) {
  const busy = phase === 'loading' || phase === 'validating';
  const isLastRound = roundIndex === ROUNDS_PER_SET - 1;

  return (
    <main className="reader">
      <article className="open-book">
        <header className="running-head">
          <span>Apocryphe</span>
          <span>{ROMAN_OVER_V[roundIndex] ?? ''}</span>
        </header>

        <div className={`pages ${phase === 'answer' ? 'pages--revealed' : ''}`}>
          {showLoading ? (
            <div className="loading-screen">chargement ...</div>
          ) : error ? (
            <div className="loading-screen" style={{ color: 'var(--red)' }}>{error}</div>
          ) : round ? (
            <div className="page-spread">
              {(['left', 'right'] as const).map((side) => (
                <BookPage
                  key={side}
                  side={side}
                  text={round[side]}
                  selected={selected === side}
                  phase={phase}
                  answer={answer}
                  onSelect={() => onSelect(side)}
                  roundIndex={roundIndex}
                />
              ))}
            </div>
          ) : null}
        </div>

        <footer className="book-foot">
          <button type="button" className="back-link" onClick={onHome} disabled={busy}>
            Retour
          </button>

          <p
            className={`verdict-line ${phase === 'answer' && answer ? (answer.correct ? 'is-correct' : 'is-wrong') : ''}`}
            aria-live="polite"
          >
            {phase === 'answer' && answer ? (answer.correct ? 'Bravo.' : 'Raté.') : ''}
          </p>

          {phase === 'reading' && (
            <button
              type="button"
              className="folio-action"
              onClick={onValidate}
              disabled={selected === null || busy}
            >
              Valider
            </button>
          )}
          {phase === 'validating' && (
            <button type="button" className="folio-action" disabled>…</button>
          )}
          {phase === 'answer' && (
            isLastRound ? (
              <button type="button" className="folio-action" onClick={onShowFinal}>
                Afficher le score
              </button>
            ) : (
              <button type="button" className="folio-action" onClick={onNext} disabled={busy}>
                Suivant
              </button>
            )
          )}
        </footer>
      </article>
    </main>
  );
}

// ---------------------------------------------------------------------------
// FinalPage
// ---------------------------------------------------------------------------

function FinalPage({
  score,
  onReplay,
  onHome,
}: {
  score: number;
  onReplay: () => void;
  onHome: () => void;
}) {
  const line = useRef(randomLine(score));

  return (
    <main className="reader">
      <article className="open-book">
        <header className="running-head">
          <span />
          <span />
        </header>

        <div className="final-body">
          <div className="final-page-summary">
            <div className="final-colophon">
              <p className="final-colophon-title">Apocryphe</p>
              <p className="final-score">SCORE : {score} / 5</p>
              <p className="final-line">{line.current}</p>
              <div className="final-rule-wrap">
                <div className="final-rule" />
                <div className="final-actions">
                  <button
                    type="button"
                    className="final-btn"
                    onClick={onHome}
                  >
                    Accueil
                  </button>
                  <button
                    type="button"
                    className="final-btn"
                    onClick={onReplay}
                  >
                    Rejouer
                  </button>
                </div>
              </div>
            </div>
          </div>
          <div className="final-page-blank" />
        </div>

        <footer className="book-foot">
          <span /><span /><span />
        </footer>
      </article>
    </main>
  );
}

// ---------------------------------------------------------------------------
// App
// ---------------------------------------------------------------------------

export default function App() {
  const [screen, setScreen] = useState<Screen>('cover');
  const [phase, setPhase] = useState<Phase>('loading');
  const [round, setRound] = useState<RoundResponse | null>(null);
  const [selected, setSelected] = useState<'left' | 'right' | null>(null);
  const [answer, setAnswer] = useState<AnswerState | null>(null);
  const [score, setScore] = useState(0);
  const [answered, setAnswered] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [showLoading, setShowLoading] = useState(false);
  const [roundIndex, setRoundIndex] = useState(0);
  const [finalScore, setFinalScore] = useState(0);

  const inflight = useRef(false);
  const loadingTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadRound = useCallback(async () => {
    setPhase('loading');
    setRound(null);
    setSelected(null);
    setAnswer(null);
    setError(null);
    setShowLoading(false);

    loadingTimer.current = setTimeout(() => setShowLoading(true), LOADING_THRESHOLD_MS);

    try {
      const data = await fetchRound();
      clearTimeout(loadingTimer.current!);
      setShowLoading(false);
      setRound(data);
      setPhase('reading');
    } catch {
      clearTimeout(loadingTimer.current!);
      setShowLoading(false);
      setError('Impossible de charger un passage. Réessayez.');
      setPhase('reading');
    }
  }, []);

  useEffect(() => {
    return () => { if (loadingTimer.current) clearTimeout(loadingTimer.current); };
  }, []);

  function start() {
    sessionStorage.removeItem(SESSION_KEY);
    setScore(0);
    setAnswered(0);
    setRoundIndex(0);
    setScreen('game');
    loadRound();
  }

  async function validate() {
    if (!round || selected === null || inflight.current) return;
    inflight.current = true;
    setPhase('validating');

    try {
      const data = await postVerify(round.roundId, selected);
      addPlayed(round.roundId);
      if (data.correct) setScore((s) => s + 1);
      setAnswered((a) => a + 1);
      setAnswer({ correct: data.correct, realSide: data.realSide, source: data.source });
      setPhase('answer');
    } catch {
      setError('Erreur lors de la validation. Réessayez.');
      setPhase('reading');
    } finally {
      inflight.current = false;
    }
  }

  function next() {
    if (inflight.current) return;
    setRoundIndex((i) => i + 1);
    loadRound();
  }

  function showFinal() {
    setFinalScore(score);
    setScreen('final');
  }

  function replay() {
    sessionStorage.removeItem(SESSION_KEY);
    setScore(0);
    setAnswered(0);
    setRoundIndex(0);
    setScreen('game');
    loadRound();
  }

  if (screen === 'cover') {
    return <Cover onStart={start} onDisclaimer={() => setScreen('disclaimer')} />;
  }
  if (screen === 'disclaimer') {
    return <Disclaimer onBack={() => setScreen('cover')} />;
  }
  if (screen === 'final') {
    return <FinalPage score={finalScore} onReplay={replay} onHome={() => setScreen('cover')} />;
  }

  return (
    <Game
      round={round}
      phase={phase}
      selected={selected}
      answer={answer}
      score={score}
      error={error}
      showLoading={showLoading}
      roundIndex={roundIndex}
      onSelect={(side) => { if (phase === 'reading') setSelected(side); }}
      onValidate={validate}
      onNext={next}
      onShowFinal={showFinal}
      onHome={() => setScreen('cover')}
    />
  );
}
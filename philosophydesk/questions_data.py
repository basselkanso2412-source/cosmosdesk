"""The Big Questions: each one lays out the main positions fairly, with the
strongest case for and against each, so readers can weigh them for themselves."""

QUESTIONS = [
    {
        'slug': 'free-will',
        'title': 'Do we have free will?',
        'area': 'Metaphysics',
        'summary': 'If every event has prior causes, can any of our choices be truly ours? '
                   'And if some events are random, does randomness help at all?',
        'intro': 'Most of us feel that, at the moment of choosing, we could have done otherwise. '
                 'But physics describes a world of causes and effects, and neuroscience finds '
                 'brain activity that precedes our awareness of deciding. The debate turns on '
                 'two questions: is the world deterministic, and would determinism rule out the '
                 'kind of freedom that matters for responsibility?',
        'positions': [
            {
                'name': 'Hard determinism',
                'view': 'Every choice is fixed by prior causes, so free will in the sense needed for '
                        'ultimate moral responsibility does not exist.',
                'for': 'It fits a scientific picture in which brains are physical systems obeying '
                       'physical laws. It also explains why our sense of choosing can be fooled.',
                'against': 'It seems to undercut praise, blame and deliberation itself. Many argue '
                           'that it confuses being caused with being coerced.',
                'thinkers': ['Baron d\'Holbach', 'Derk Pereboom (hard incompatibilism)'],
            },
            {
                'name': 'Compatibilism',
                'view': 'Freedom means acting from your own reasons and desires, without coercion. '
                        'That is compatible with determinism.',
                'for': 'It matches how we actually judge responsibility in law and daily life, '
                       'and does not depend on unsettled physics. It is the majority view among '
                       'professional philosophers.',
                'against': 'Critics call it a "wretched subterfuge" (Kant\'s phrase): if your '
                           'desires were themselves fixed long before you were born, in what '
                           'sense are they up to you?',
                'thinkers': ['David Hume', 'Daniel Dennett', 'Harry Frankfurt'],
            },
            {
                'name': 'Libertarian free will',
                'view': 'Some choices are not fixed by prior causes: the agent is a genuine '
                        'originator of action.',
                'for': 'It takes our experience of choosing at face value and secures robust '
                       'responsibility.',
                'against': 'It must explain how an undetermined choice differs from a random one, '
                           'and how such agency fits with physics.',
                'thinkers': ['Thomas Reid', 'Robert Kane', 'Roderick Chisholm'],
            },
        ],
        'experiments': ['frankfurt-cases', 'libet'],
        'key_terms': ['Determinism', 'Compatibilism'],
        'start_with': 'Daniel Dennett, "Elbow Room" (1984); Robert Kane, "A Contemporary Introduction to Free Will" (2005)',
    },
    {
        'slug': 'mind-body',
        'title': 'How does the mind relate to the body?',
        'area': 'Philosophy of mind',
        'summary': 'Why does any physical process feel like something from the inside? '
                   'The "hard problem" of consciousness.',
        'intro': 'Neuroscience can map which brain regions light up when you see red. What it has '
                 'not explained is why there is anything it is like to see red at all. David '
                 'Chalmers called this "the hard problem of consciousness" (1995). Answers range '
                 'from "the mind is the brain" to "the mind is fundamental."',
        'positions': [
            {
                'name': 'Physicalism',
                'view': 'Everything, including the mind, is physical. Mental states are brain states '
                        'or functions of them.',
                'for': 'Brain damage, drugs and stimulation change the mind in precise ways. '
                       'Physics appears causally closed, leaving no room for non-physical causes.',
                'against': 'It struggles to explain subjective experience (qualia). Thought '
                           'experiments such as Mary\'s Room suggest physical facts leave '
                           'something out.',
                'thinkers': ['Daniel Dennett', 'Patricia Churchland', 'J. J. C. Smart'],
            },
            {
                'name': 'Substance dualism',
                'view': 'Mind and body are two different kinds of thing.',
                'for': 'It fits the felt difference between thoughts and objects, and the '
                       'apparent privacy of experience.',
                'against': 'The interaction problem: how could a non-physical mind move a '
                           'physical body without breaking conservation laws?',
                'thinkers': ['René Descartes', 'Richard Swinburne'],
            },
            {
                'name': 'Property dualism and panpsychism',
                'view': 'There is one kind of stuff, but it has both physical and experiential '
                        'properties, possibly all the way down.',
                'for': 'It takes consciousness seriously without a second substance.',
                'against': 'The combination problem: how do tiny bits of experience add up to '
                           'one unified mind?',
                'thinkers': ['David Chalmers', 'Philip Goff', 'Galen Strawson'],
            },
        ],
        'experiments': ['marys-room', 'chinese-room', 'zombie'],
        'key_terms': ['Qualia', 'Physicalism'],
        'start_with': 'Thomas Nagel, "What Is It Like to Be a Bat?" (1974, a short essay); Susan Blackmore, "Consciousness: A Very Short Introduction"',
    },
    {
        'slug': 'knowledge',
        'title': 'What can we know?',
        'area': 'Epistemology',
        'summary': 'What separates knowledge from lucky guessing, and can we ever rule out '
                   'that we are radically deceived?',
        'intro': 'Since Plato, knowledge has often been defined as "justified true belief." In '
                 'a three-page paper (1963), Edmund Gettier showed cases where a belief is '
                 'justified and true but still not knowledge. Meanwhile the sceptic asks how you '
                 'know you are not dreaming right now.',
        'positions': [
            {
                'name': 'Rationalism',
                'view': 'Some knowledge comes from reason alone, independent of experience.',
                'for': 'Mathematics and logic seem known without observation, and necessarily.',
                'against': 'It is unclear how pure reason could tell us anything about the '
                           'actual world.',
                'thinkers': ['René Descartes', 'Baruch Spinoza', 'G. W. Leibniz'],
            },
            {
                'name': 'Empiricism',
                'view': 'All substantive knowledge comes from experience.',
                'for': 'It explains the success of science and keeps claims testable.',
                'against': 'Induction: experience shows what has happened, not what must happen. '
                           'Hume argued we have no non-circular justification for expecting the '
                           'future to resemble the past.',
                'thinkers': ['John Locke', 'David Hume'],
            },
            {
                'name': 'Fallibilism',
                'view': 'We can know things without being certain of them.',
                'for': 'It answers the sceptic without demanding the impossible, and describes '
                       'how science actually works.',
                'against': 'Some find "I know it, but I might be wrong" close to a contradiction.',
                'thinkers': ['C. S. Peirce', 'Karl Popper'],
            },
        ],
        'experiments': ['evil-demon', 'gettier', 'brain-in-vat'],
        'key_terms': ['Epistemology', 'A priori', 'Induction'],
        'start_with': 'Bertrand Russell, "The Problems of Philosophy" (1912), short and very clear',
    },
    {
        'slug': 'ethics',
        'title': 'What makes an action right?',
        'area': 'Ethics',
        'summary': 'Consequences, duties, or character? Three great traditions answer differently.',
        'intro': 'Is lying wrong because of what it does, because of what it is, or because of '
                 'what it says about the liar? Normative ethics has three main families of '
                 'answers. Many philosophers now borrow from all three.',
        'positions': [
            {
                'name': 'Consequentialism (utilitarianism)',
                'view': 'The right action is the one with the best overall outcome, usually the '
                        'most well-being for everyone affected.',
                'for': 'It is impartial and practical, and it explains why suffering matters.',
                'against': 'It seems to permit terrible acts when the numbers work out, such as '
                           'punishing an innocent person to calm a mob.',
                'thinkers': ['Jeremy Bentham', 'John Stuart Mill', 'Peter Singer'],
            },
            {
                'name': 'Deontology',
                'view': 'Some acts are required or forbidden in themselves, whatever the '
                        'consequences.',
                'for': 'It protects rights and the dignity of persons, and treats no one as a '
                       'mere tool.',
                'against': 'Rigid rules can produce absurd results, as when Kant held you may not '
                           'lie even to a murderer asking where your friend is hiding.',
                'thinkers': ['Immanuel Kant', 'W. D. Ross', 'Christine Korsgaard'],
            },
            {
                'name': 'Virtue ethics',
                'view': 'Ask what a person of good character would do. Ethics is about becoming '
                        'courageous, honest, just and wise.',
                'for': 'It captures moral growth, emotion and judgement, which rule systems miss.',
                'against': 'It can give vague guidance in hard cases: "do what the virtuous '
                           'person would do" does not say what that is.',
                'thinkers': ['Aristotle', 'Confucius', 'Philippa Foot'],
            },
        ],
        'experiments': ['trolley', 'experience-machine', 'drowning-child'],
        'key_terms': ['Utilitarianism', 'Categorical imperative', 'Eudaimonia'],
        'start_with': 'Michael Sandel, "Justice: What\'s the Right Thing to Do?" (2009)',
    },
    {
        'slug': 'god',
        'title': 'Does God exist?',
        'area': 'Philosophy of religion',
        'summary': 'The classic arguments for and against, stated at their strongest.',
        'intro': 'Few questions have been argued over longer. Philosophers sort the arguments '
                 'into families: arguments from the existence of the world, from its order, '
                 'from the concept of God, and, on the other side, from evil and from '
                 'divine hiddenness.',
        'positions': [
            {
                'name': 'Theism',
                'view': 'A perfect personal God exists.',
                'for': 'Cosmological arguments (why is there something rather than nothing?), '
                       'fine-tuning arguments, the moral argument, and religious experience.',
                'against': 'The problem of evil: why would a perfectly good and all-powerful God '
                           'allow so much pointless suffering?',
                'thinkers': ['Thomas Aquinas', 'Al-Ghazali', 'Alvin Plantinga'],
            },
            {
                'name': 'Atheism',
                'view': 'No God exists.',
                'for': 'The problem of evil, divine hiddenness, and the success of naturalistic '
                       'explanation. Parsimony: do not multiply entities beyond need.',
                'against': 'It must answer why the universe exists at all and why its laws '
                           'permit life, or argue that these questions need no answer.',
                'thinkers': ['David Hume', 'J. L. Mackie', 'Graham Oppy'],
            },
            {
                'name': 'Agnosticism',
                'view': 'We do not or cannot know whether God exists.',
                'for': 'It respects the strength of arguments on both sides.',
                'against': 'Critics say the evidence is not actually balanced, so suspending '
                           'judgement is itself a mistake.',
                'thinkers': ['Protagoras', 'T. H. Huxley (who coined the word)'],
            },
        ],
        'experiments': ['pascals-wager', 'euthyphro'],
        'key_terms': ['Theism', 'Problem of evil'],
        'start_with': 'J. L. Mackie, "The Miracle of Theism" (1982), read alongside Richard Swinburne, "Is There a God?" (1996)',
    },
    {
        'slug': 'identity',
        'title': 'What makes you, you?',
        'area': 'Metaphysics',
        'summary': 'Your cells are replaced, your memories fade. What keeps you the same person over time?',
        'intro': 'You are not made of the same matter you were made of as a child, and you '
                 'remember little of being two years old. Yet we say it was you. Theories of '
                 'personal identity try to say what that sameness consists in, and some '
                 'conclude it matters less than we think.',
        'positions': [
            {
                'name': 'Psychological continuity',
                'view': 'You are the same person as long as there is an overlapping chain of '
                        'memory, personality and intention.',
                'for': 'It explains our intuition that a full "brain transplant" would take you '
                       'with it.',
                'against': 'Duplication cases: if two people end up psychologically continuous '
                           'with you, which one is you?',
                'thinkers': ['John Locke', 'Derek Parfit'],
            },
            {
                'name': 'Biological (animalism)',
                'view': 'You are a human organism. You persist as long as that animal lives.',
                'for': 'It is simple and explains how you once existed as a fetus with no '
                       'memories.',
                'against': 'It seems to say you would stay behind in a body even if your whole '
                           'mind were moved elsewhere.',
                'thinkers': ['Eric Olson'],
            },
            {
                'name': 'No-self (anattā) and bundle views',
                'view': 'There is no fixed self, only a changing stream of experiences.',
                'for': 'Introspection finds perceptions, never a perceiver behind them.',
                'against': 'Who, then, has the experiences, makes plans and takes responsibility?',
                'thinkers': ['The Buddha', 'David Hume'],
            },
        ],
        'experiments': ['ship-of-theseus', 'teleporter'],
        'key_terms': ['Personal identity'],
        'start_with': 'Derek Parfit, "Reasons and Persons" (1984), Part Three',
    },
    {
        'slug': 'meaning',
        'title': 'What is the meaning of life?',
        'area': 'Existentialism and ethics',
        'summary': 'Is meaning given, made or missing? And how should we live if the universe is indifferent?',
        'intro': 'Philosophers usually split the question in two: does life as a whole have a '
                 'purpose, and what makes an individual life meaningful? You can answer the '
                 'second without settling the first.',
        'positions': [
            {
                'name': 'Supernaturalism',
                'view': 'Meaning comes from a relationship with God or a transcendent order.',
                'for': 'It offers an objective purpose that outlasts any single life.',
                'against': 'Being made for someone else\'s purpose may not make a life meaningful '
                           'to the one who lives it.',
                'thinkers': ['Augustine', 'Leo Tolstoy (in "A Confession")'],
            },
            {
                'name': 'Existentialism',
                'view': 'There is no given meaning. We create it through free choices and '
                        'commitments, and must own them.',
                'for': 'It takes freedom and responsibility seriously and refuses comforting '
                       'illusions.',
                'against': 'If meaning is created, can any choice be better than another?',
                'thinkers': ['Jean-Paul Sartre', 'Simone de Beauvoir', 'Albert Camus'],
            },
            {
                'name': 'Objective naturalism',
                'view': 'A life is meaningful when subjective engagement meets something objectively '
                        'worthwhile: "meaning arises when subjective attraction meets objective '
                        'attractiveness."',
                'for': 'It explains why a life spent counting blades of grass seems empty however '
                       'much the person enjoys it.',
                'against': 'Who decides what is objectively worthwhile?',
                'thinkers': ['Susan Wolf', 'Thaddeus Metz'],
            },
        ],
        'experiments': ['sisyphus', 'experience-machine'],
        'key_terms': ['Absurd', 'Existentialism'],
        'start_with': 'Albert Camus, "The Myth of Sisyphus" (1942); Susan Wolf, "Meaning in Life and Why It Matters" (2010)',
    },
    {
        'slug': 'justice',
        'title': 'What is a just society?',
        'area': 'Political philosophy',
        'summary': 'Why should anyone obey a government, and how should a society share out its goods?',
        'intro': 'Social contract theorists ask what free and equal people would agree to. Others '
                 'start from rights, from equality, or from community. These answers shape '
                 'today\'s arguments about taxes, welfare and liberty.',
        'positions': [
            {
                'name': 'Liberal egalitarianism',
                'view': 'Choose principles from behind a "veil of ignorance". Inequalities are '
                        'justified only if they benefit the least well off.',
                'for': 'It builds fairness into the procedure itself.',
                'against': 'It may ignore how holdings were acquired, and whether people deserve '
                           'what they earn.',
                'thinkers': ['John Rawls'],
            },
            {
                'name': 'Libertarianism',
                'view': 'People have strong rights over themselves and their property. The state '
                        'should be minimal.',
                'for': 'It respects individual liberty and consent.',
                'against': 'Starting positions are shaped by luck and past injustice, so free '
                           'exchange may entrench unfairness.',
                'thinkers': ['Robert Nozick', 'John Locke (natural rights)'],
            },
            {
                'name': 'Communitarianism',
                'view': 'We are formed by communities and traditions. Justice must reflect shared '
                        'goods, not only individual choices.',
                'for': 'It matches how people actually find identity and obligation.',
                'against': 'Communities can oppress minorities and dissenters.',
                'thinkers': ['Michael Sandel', 'Alasdair MacIntyre', 'Confucius'],
            },
        ],
        'experiments': ['veil-of-ignorance', 'wilt-chamberlain'],
        'key_terms': ['Social contract', 'Veil of ignorance'],
        'start_with': 'Jonathan Wolff, "An Introduction to Political Philosophy"',
    },
    {
        'slug': 'death',
        'title': 'Should we fear death?',
        'area': 'Ethics',
        'summary': 'If death is the end of experience, can it be bad for the one who dies?',
        'intro': 'Epicurus argued that death is nothing to us: while we exist, death is not here, '
                 'and when death is here, we no longer exist. Many find the argument hard to '
                 'refute and impossible to believe.',
        'positions': [
            {
                'name': 'Epicureanism',
                'view': 'Death is not bad for the one who dies, because there is no one left to '
                        'be harmed.',
                'for': 'It is logically tidy and can free people from dread.',
                'against': 'Harms do not have to be felt: being betrayed behind your back seems '
                           'bad for you even if you never find out.',
                'thinkers': ['Epicurus', 'Lucretius'],
            },
            {
                'name': 'Deprivation account',
                'view': 'Death is bad because it deprives us of the goods we would otherwise '
                        'have had.',
                'for': 'It explains why an early death seems worse than a late one.',
                'against': 'Lucretius\'s symmetry argument: we do not mourn the eternity before '
                           'we were born, so why the one after?',
                'thinkers': ['Thomas Nagel', 'Shelly Kagan'],
            },
            {
                'name': 'Immortality may be worse',
                'view': 'An endless life would eventually become meaningless or tedious.',
                'for': 'Finitude gives choices weight and urgency.',
                'against': 'People can imagine many lifetimes\' worth of projects.',
                'thinkers': ['Bernard Williams ("The Makropulos Case")', 'Martin Heidegger'],
            },
        ],
        'experiments': [],
        'key_terms': ['Stoicism'],
        'start_with': 'Shelly Kagan, "Death" (2012), based on his popular Yale course',
    },
    {
        'slug': 'reality',
        'title': 'What is real?',
        'area': 'Metaphysics',
        'summary': 'Is the world as it appears, or is appearance a shadow of something deeper?',
        'intro': 'Plato thought the world of the senses was a shadow of eternal Forms. Kant argued '
                 'we only ever know things as they appear to minds like ours. Modern versions ask '
                 'whether numbers, laws and possible worlds exist, and whether we might live in '
                 'a simulation.',
        'positions': [
            {
                'name': 'Realism',
                'view': 'A world exists independently of our minds, and we can know something about it.',
                'for': 'The success of science is hard to explain unless it is getting at '
                       'something real.',
                'against': 'We only ever meet the world through our senses and concepts.',
                'thinkers': ['Aristotle', 'Hilary Putnam (early)'],
            },
            {
                'name': 'Idealism',
                'view': 'Reality is fundamentally mental: "to be is to be perceived."',
                'for': 'Everything we encounter is, in the first place, an experience.',
                'against': 'It seems to make the existence of unobserved things mysterious.',
                'thinkers': ['George Berkeley', 'Bernardo Kastrup'],
            },
            {
                'name': 'Transcendental idealism',
                'view': 'We know things only as they appear (phenomena), structured by space, time '
                        'and causality supplied by the mind. Things in themselves are unknowable.',
                'for': 'It explains why geometry and causality seem both universal and certain.',
                'against': 'How can we say anything about things in themselves, even that they exist?',
                'thinkers': ['Immanuel Kant'],
            },
        ],
        'experiments': ['cave', 'brain-in-vat'],
        'key_terms': ['Metaphysics', 'Idealism'],
        'start_with': 'Plato, "Republic", Book VII (the allegory of the cave)',
    },
]

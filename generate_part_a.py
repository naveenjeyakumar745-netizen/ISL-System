"""
22CSPC601 – Artificial Intelligence and Machine Learning
Part A: 2-Mark Questions and Answers PDF Generator
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import KeepTogether
import os

OUTPUT_PATH = r"C:\Users\navee\.gemini\antigravity-ide\scratch\isl-system\22CSPC601_Part_A_2_Marks_Unit_Wise.pdf"

# ─── STYLES ───────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()

    styles = {}

    styles['cover_title'] = ParagraphStyle(
        'cover_title', fontSize=20, leading=26, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'),
        spaceAfter=10
    )
    styles['cover_sub'] = ParagraphStyle(
        'cover_sub', fontSize=13, leading=18, alignment=TA_CENTER,
        fontName='Helvetica', textColor=colors.HexColor('#37474f'),
        spaceAfter=6
    )
    styles['cover_label'] = ParagraphStyle(
        'cover_label', fontSize=11, leading=15, alignment=TA_CENTER,
        fontName='Helvetica', textColor=colors.HexColor('#546e7a'),
        spaceAfter=4
    )
    styles['unit_heading'] = ParagraphStyle(
        'unit_heading', fontSize=14, leading=20, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.white,
        spaceBefore=10, spaceAfter=6,
        leftIndent=8, rightIndent=8,
        backColor=colors.HexColor('#1a237e'),
        borderPad=6
    )
    styles['section_heading'] = ParagraphStyle(
        'section_heading', fontSize=11, leading=15, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'),
        spaceBefore=8, spaceAfter=4
    )
    styles['q_number'] = ParagraphStyle(
        'q_number', fontSize=10, leading=14, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#bf360c'),
        spaceBefore=8, spaceAfter=2
    )
    styles['question'] = ParagraphStyle(
        'question', fontSize=10, leading=14, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#212121'),
        spaceBefore=0, spaceAfter=3
    )
    styles['answer'] = ParagraphStyle(
        'answer', fontSize=9.5, leading=14, alignment=TA_JUSTIFY,
        fontName='Helvetica', textColor=colors.HexColor('#263238'),
        spaceBefore=0, spaceAfter=6,
        leftIndent=12
    )
    styles['formula'] = ParagraphStyle(
        'formula', fontSize=9.5, leading=13, alignment=TA_LEFT,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1b5e20'),
        spaceBefore=2, spaceAfter=2,
        leftIndent=20,
        backColor=colors.HexColor('#f1f8e9'),
        borderPad=4
    )
    styles['pyq_tag'] = ParagraphStyle(
        'pyq_tag', fontSize=8.5, leading=12, alignment=TA_LEFT,
        fontName='Helvetica-Oblique', textColor=colors.HexColor('#6a1b9a'),
        spaceBefore=0, spaceAfter=4, leftIndent=12
    )
    styles['toc_title'] = ParagraphStyle(
        'toc_title', fontSize=14, leading=20, alignment=TA_CENTER,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'),
        spaceAfter=12
    )
    styles['toc_item'] = ParagraphStyle(
        'toc_item', fontSize=10, leading=16, alignment=TA_LEFT,
        fontName='Helvetica', textColor=colors.HexColor('#37474f'),
        leftIndent=20, spaceAfter=2
    )
    styles['note'] = ParagraphStyle(
        'note', fontSize=9, leading=13, alignment=TA_LEFT,
        fontName='Helvetica-Oblique', textColor=colors.HexColor('#455a64'),
        spaceBefore=4, spaceAfter=4, leftIndent=12,
        backColor=colors.HexColor('#e3f2fd'), borderPad=4
    )
    styles['footer'] = ParagraphStyle(
        'footer', fontSize=8, alignment=TA_CENTER,
        fontName='Helvetica', textColor=colors.grey
    )
    return styles


# ─── CONTENT DATA ─────────────────────────────────────────────────────────────

UNITS = [
    {
        "title": "UNIT 1 – PROBLEM SOLVING AND SEARCH",
        "questions": [
            {
                "q": "List the various types of Problem-Solving Agents in an intelligent system.",
                "a": "Problem-Solving Agents are classified as: (1) Simple Reflex Agents – act on current percept; (2) Model-Based Reflex Agents – maintain an internal state; (3) Goal-Based Agents – act to achieve goals; (4) Utility-Based Agents – maximize a performance measure; (5) Learning Agents – improve performance through experience.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q1)"
            },
            {
                "q": "What is Local Search in Problem Solving?",
                "a": "Local Search is a search strategy that operates on a single current state rather than exploring paths from the start. It moves to neighbouring states to find a goal or optimize an objective function. Examples: Hill Climbing, Simulated Annealing, Genetic Algorithms. It uses very little memory and is suitable for large or infinite state spaces.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q2)"
            },
            {
                "q": "List the various Applications of Artificial Intelligence.",
                "a": "AI applications include: (1) Natural Language Processing (chatbots, translation); (2) Computer Vision (face recognition, medical imaging); (3) Robotics (autonomous robots); (4) Expert Systems (diagnosis, decision support); (5) Game Playing (Chess, Go); (6) Autonomous Vehicles; (7) Recommendation Systems; (8) Speech Recognition.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q3)"
            },
            {
                "q": "Mention the purpose of A* Search Strategy.",
                "a": "A* Search finds the optimal (least-cost) path from a start node to a goal node by using the evaluation function f(n) = g(n) + h(n), where g(n) is the actual cost from start to node n and h(n) is the heuristic estimate from n to the goal. It is both complete and optimal when h(n) is admissible (never overestimates).",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q4)"
            },
            {
                "q": "How does A* Search differ from Greedy Best-First Search?",
                "a": "A* uses f(n) = g(n) + h(n) — it considers both the actual cost already spent (g) and the estimated remaining cost (h). Greedy Best-First Search uses only f(n) = h(n), ignoring the actual path cost. A* is optimal and complete; Greedy BFS is neither. A* expands fewer nodes than Greedy BFS for the same result.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q2)"
            },
            {
                "q": "Infer the concept of Depth First Search (DFS).",
                "a": "DFS is an uninformed search strategy that explores the deepest node in the current frontier first using a LIFO stack. It goes as deep as possible along one branch before backtracking. Time complexity: O(b^m); Space complexity: O(bm). DFS is not complete (may loop) and not optimal, but uses much less memory than BFS.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q5)"
            },
            {
                "q": "Mention the purpose of heuristics in search algorithms.",
                "a": "A heuristic function h(n) estimates the cost from node n to the goal using domain-specific knowledge, guiding search toward the goal efficiently. It reduces the number of nodes expanded compared to uninformed search. Example: Straight-line distance as a heuristic for road map navigation. A good heuristic must be admissible (h(n) ≤ h*(n)).",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q1)"
            },
            {
                "q": "Explain about Optimization Problems.",
                "a": "An optimization problem requires finding the best solution (maximum or minimum of an objective function) from all feasible solutions. In AI, local search algorithms like Hill Climbing and Simulated Annealing solve optimization problems by iteratively improving the current solution. Examples: Travelling Salesman Problem (TSP), scheduling, hyperparameter tuning in ML.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q6)"
            },
            {
                "q": "What is meant by Acting under Uncertainty?",
                "a": "Acting under uncertainty refers to an agent making decisions when it does not have complete or certain information about the world. Agents use probability theory, Bayesian networks, and belief states to represent uncertainty and make rational decisions. Example: A medical diagnosis system recommending treatment without a definitive test result.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q7)"
            },
            {
                "q": "Define Constraint Satisfaction Problem (CSP).",
                "a": "A CSP is defined by three components: (1) Variables X = {X1, X2, ..., Xn}; (2) Domains Di for each variable; (3) Constraints C specifying allowed value combinations. A solution is a complete assignment of values to all variables satisfying every constraint. Example: N-Queens, Map Colouring, Sudoku.",
                "pyq": None
            },
            {
                "q": "What is Backtracking in CSP?",
                "a": "Backtracking is a depth-first search algorithm for CSPs that assigns values to variables one at a time, checks constraint satisfaction after each assignment, and backtracks (undoes the last assignment) when no legal value exists for the current variable. It is more efficient than naive enumeration as it avoids many invalid assignments.",
                "pyq": None
            },
            {
                "q": "Define Forward Checking in CSP.",
                "a": "Forward Checking is a CSP technique that, after assigning a value to a variable, immediately removes inconsistent values from the domains of all unassigned neighbouring variables. If any domain becomes empty, it backtracks immediately without further exploration, enabling early failure detection.",
                "pyq": None
            },
            {
                "q": "What is the MRV (Minimum Remaining Values) heuristic?",
                "a": "MRV heuristic selects the variable with the fewest legal values remaining in its domain as the next variable to assign. Also called the 'fail-first' heuristic, it detects conflicts early and reduces backtracking. Formula: Choose variable Xi with minimum |Di| among unassigned variables.",
                "pyq": None
            },
            {
                "q": "Define an admissible heuristic.",
                "a": "A heuristic h(n) is admissible if it never overestimates the true cost to reach the goal: h(n) ≤ h*(n) for all nodes n, where h*(n) is the actual optimal cost. An admissible heuristic guarantees A* finds the optimal solution. Example: Straight-line distance is admissible for road navigation.",
                "pyq": None
            },
            {
                "q": "What is Hill Climbing? What is its limitation?",
                "a": "Hill Climbing is a local search algorithm that starts at a current state and moves to a neighbouring state with a higher value (objective function). It terminates when no neighbour has a higher value. Limitation: Gets stuck at local maxima, plateaus, and ridges — it cannot guarantee a globally optimal solution.",
                "pyq": None
            },
            {
                "q": "What is Simulated Annealing?",
                "a": "Simulated Annealing is a probabilistic local search algorithm that escapes local optima by occasionally accepting worse moves with a probability P = e^(-deltaE/T), where deltaE is the change in objective and T is the 'temperature' that decreases over time (cooling schedule). As T → 0, it becomes Hill Climbing.",
                "formula": "P(accept worse move) = e^(−ΔE / T)"
            },
            {
                "q": "Compare BFS and DFS.",
                "a": "BFS uses a FIFO queue, explores level by level, is complete and optimal (uniform cost), with time O(b^d) and space O(b^d). DFS uses a LIFO stack, explores depth-first, is neither complete nor optimal, with time O(b^m) and space O(bm). BFS guarantees the shallowest solution; DFS uses less memory.",
                "pyq": None
            },
            {
                "q": "What is Iterative Deepening Search (IDS)?",
                "a": "IDS applies Depth-Limited Search repeatedly with increasing depth limits (0, 1, 2, ...) until the goal is found. It combines BFS's completeness and optimality with DFS's low memory usage O(bd). Though it re-expands nodes, the overhead is negligible for large branching factors.",
                "pyq": None
            },
        ]
    },
    {
        "title": "UNIT 2 – PROBABILISTIC REASONING",
        "questions": [
            {
                "q": "Write the advantages of Probabilistic Reasoning.",
                "a": "Advantages: (1) Handles uncertainty and incomplete information; (2) Provides a mathematically sound framework; (3) Combines prior knowledge with observed evidence; (4) Supports decision-making under uncertainty; (5) Models complex real-world situations more accurately than rule-based systems; (6) Bayesian networks enable efficient inference.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q8)"
            },
            {
                "q": "How can Bayesian Inference support Classification?",
                "a": "Bayesian Inference classifies by computing the posterior probability P(class|data) = P(data|class) × P(class) / P(data) for each class and selecting the class with the highest posterior. The Naïve Bayes classifier applies this with the conditional independence assumption, making computation efficient even for high-dimensional data.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q9)",
                "formula": "P(C|X) = P(X|C) × P(C) / P(X)"
            },
            {
                "q": "Mention the use of Bayesian Networks.",
                "a": "Bayesian Networks are used for: (1) Medical diagnosis (disease prediction); (2) Spam email filtering; (3) Fault diagnosis in engineering systems; (4) Risk assessment in finance; (5) Speech and handwriting recognition; (6) Gene expression analysis in bioinformatics; (7) Decision support systems.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q10)"
            },
            {
                "q": "Define convergence in sampling methods.",
                "a": "Convergence in sampling methods refers to the property that as the number of samples increases, the estimated probability distribution approaches the true distribution. A sampling method is said to have converged when further sampling does not significantly change the estimates. Gibbs Sampling and MCMC methods converge given sufficient samples.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q1 next paper)"
            },
            {
                "q": "Mention any two approximate inference techniques.",
                "a": "Two approximate inference techniques: (1) Rejection Sampling – generates random samples from the prior and retains only those consistent with evidence; (2) Likelihood Weighting – fixes evidence variables and weights each sample by the likelihood of the evidence given the sample values.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q2 next paper)"
            },
            {
                "q": "Why is approximate inference needed in Bayesian Networks? Applications?",
                "a": "Exact inference in Bayesian Networks is NP-hard for large, complex networks with many variables. Approximate inference provides computationally feasible estimates. Applications: Medical decision support (large patient data), robotics (real-time sensor fusion), spam filtering (millions of emails), financial risk modelling with complex dependencies.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q3)"
            },
            {
                "q": "State Bayes' Theorem.",
                "a": "Bayes' Theorem computes the posterior probability of a hypothesis H given evidence E: P(H|E) = P(E|H) × P(H) / P(E), where P(H) is the prior probability, P(E|H) is the likelihood, P(E) is the marginal probability (normalizing constant), and P(H|E) is the posterior probability.",
                "formula": "P(H|E) = [P(E|H) × P(H)] / P(E)"
            },
            {
                "q": "Define causal network / Bayesian Network.",
                "a": "A Bayesian Network (causal network) is a directed acyclic graph (DAG) where nodes represent random variables and directed edges represent probabilistic dependencies. Each node has a Conditional Probability Table (CPT) specifying P(node | parents). It compactly represents the joint probability distribution of all variables.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q3)"
            },
            {
                "q": "Interpret the concept of conditional probability.",
                "a": "Conditional probability P(A|B) is the probability of event A given that event B has already occurred: P(A|B) = P(A ∩ B) / P(B). It measures how the probability of A is updated when B is known. Conditional independence: X is conditionally independent of Y given Z if P(X|Y,Z) = P(X|Z).",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q4)",
                "formula": "P(A|B) = P(A ∩ B) / P(B)"
            },
            {
                "q": "Define variable elimination in Bayesian Networks.",
                "a": "Variable Elimination is an exact inference algorithm that computes marginal probabilities by eliminating non-query, non-evidence variables one at a time through summing (marginalising). It avoids repeated computation by storing intermediate factors. More efficient than full enumeration for sparse networks.",
                "pyq": None
            },
            {
                "q": "What is Rejection Sampling?",
                "a": "Rejection Sampling generates random samples from the prior distribution and rejects samples inconsistent with observed evidence. The remaining samples approximate the posterior distribution. Drawback: Very inefficient when evidence has low probability — most samples are rejected. Time complexity increases exponentially with evidence.",
                "pyq": None
            },
            {
                "q": "What is Likelihood Weighting?",
                "a": "Likelihood Weighting is an approximate inference technique that fixes evidence variables at observed values and generates samples for non-evidence variables using the Bayesian Network. Each sample is weighted by the probability of evidence given the sample. It improves on Rejection Sampling by never discarding samples.",
                "pyq": None
            },
            {
                "q": "Differentiate Generative and Discriminative Models.",
                "a": "Generative models learn P(X, Y) — the joint distribution of input X and label Y — and can generate new samples (e.g., Naïve Bayes, Gaussian Mixture Models). Discriminative models learn P(Y|X) — the conditional distribution directly — focusing on the decision boundary (e.g., Logistic Regression, SVM). Discriminative models typically achieve better classification accuracy.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q9 next paper)"
            },
            {
                "q": "What is the conditional independence assumption in Naïve Bayes?",
                "a": "The Naïve Bayes classifier assumes that all features X1, X2, ..., Xn are conditionally independent given the class label C: P(X1, X2,...,Xn|C) = P(X1|C) × P(X2|C) × ... × P(Xn|C). Though often violated in practice, this simplification makes computation tractable and produces good results in many real-world scenarios.",
                "formula": "P(X1,...,Xn|C) = ∏ P(Xi|C)"
            },
        ]
    },
    {
        "title": "UNIT 3 – SUPERVISED MACHINE LEARNING",
        "questions": [
            {
                "q": "Distinguish between regression and classification.",
                "a": "Classification predicts a discrete class label (e.g., spam/not spam, cat/dog) using algorithms like SVM, Logistic Regression, Decision Trees. Regression predicts a continuous numerical value (e.g., house price, temperature) using algorithms like Linear Regression, SVR. Both are supervised learning tasks requiring labelled training data.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q5)"
            },
            {
                "q": "Define Hyperplane in Machine Learning.",
                "a": "A hyperplane is a decision boundary of dimension (n-1) in an n-dimensional feature space that separates data points of different classes. For 2D data: a line (w1x1 + w2x2 + b = 0); for 3D: a plane; for n-D: a hyperplane wᵀx + b = 0. In SVM, the optimal hyperplane maximises the margin between classes.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q10 next paper)",
                "formula": "wᵀx + b = 0"
            },
            {
                "q": "What is the objectives of machine learning?",
                "a": "Objectives of Machine Learning: (1) Learn patterns from data without explicit programming; (2) Make accurate predictions or decisions on new, unseen data; (3) Generalise well beyond training data; (4) Minimise prediction error using an optimisation criterion; (5) Automate complex tasks like image recognition, natural language understanding, and fraud detection.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q4)"
            },
            {
                "q": "List the types of Logistic Regression.",
                "a": "Logistic Regression types: (1) Binary Logistic Regression – predicts one of two classes (0 or 1) using the sigmoid function; (2) Multinomial Logistic Regression – predicts among three or more classes without ordering, using softmax; (3) Ordinal Logistic Regression – predicts ordered categories (e.g., low/medium/high).",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q5)"
            },
            {
                "q": "Mention the real-world applications of the Naïve Bayes algorithm.",
                "a": "Applications of Naïve Bayes: (1) Email spam filtering; (2) Sentiment analysis (positive/negative review classification); (3) Document categorisation and text classification; (4) Medical diagnosis based on symptoms; (5) Real-time face detection; (6) Weather prediction; (7) Recommendation systems.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q6)"
            },
            {
                "q": "What is gradient? How is Gradient Descent useful in machine learning?",
                "a": "A gradient is the vector of partial derivatives of a function, pointing in the direction of steepest increase. Gradient Descent minimises a cost/loss function by iteratively updating parameters in the opposite direction of the gradient: θ = θ − α ∇J(θ), where α is the learning rate. Used in training Logistic Regression, Neural Networks, SVM, etc.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q7)",
                "formula": "θ := θ − α × ∇J(θ)"
            },
            {
                "q": "Give an account on the Random Forest algorithm.",
                "a": "Random Forest is an ensemble learning algorithm that builds multiple decision trees on bootstrap samples of training data. Each tree uses a random subset of features at each split (random feature selection). Final prediction is by majority voting (classification) or averaging (regression). It reduces overfitting compared to a single decision tree.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q6)"
            },
            {
                "q": "What are Support Vectors in SVM?",
                "a": "Support Vectors are the data points from each class that lie closest to the decision hyperplane. They are the most difficult points to classify and directly determine the position and orientation of the optimal hyperplane. The margin is defined as the distance between the support vectors of the two classes: margin = 2 / ||w||.",
                "formula": "Margin = 2 / ||w||"
            },
            {
                "q": "What are Kernel Functions in SVM? Give examples.",
                "a": "Kernel functions map input data into a higher-dimensional feature space to make non-linearly separable data separable. Common kernels: (1) Linear: K(x,z) = xᵀz; (2) Polynomial: K(x,z) = (xᵀz + c)^d; (3) RBF/Gaussian: K(x,z) = exp(−||x−z||² / 2σ²); (4) Sigmoid: K(x,z) = tanh(αxᵀz + c). RBF is most widely used.",
                "formula": "RBF: K(x,z) = exp(−||x−z||² / 2σ²)"
            },
            {
                "q": "What is Bootstrap Sampling in Random Forest?",
                "a": "Bootstrap Sampling (Bagging) creates each training subset for a decision tree by randomly sampling N data points from the original dataset with replacement. This means some samples appear multiple times and others not at all. Approximately 63% of original samples appear in each bootstrap sample; the remaining ~37% are called out-of-bag (OOB) samples used for validation.",
                "pyq": None
            },
            {
                "q": "Define Multiple Regression.",
                "a": "Multiple Regression is a regression model that predicts a continuous output variable Y using two or more input features X1, X2, ..., Xn. The model is: Y = b0 + b1X1 + b2X2 + ... + bnXn + ε, where b0 is the intercept, b1...bn are coefficients, and ε is the error term. Parameters are estimated by minimising the sum of squared errors (OLS).",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q8 next paper)",
                "formula": "Y = b0 + b1X1 + b2X2 + ... + bnXn"
            },
            {
                "q": "What is the Sigmoid Function in Logistic Regression?",
                "a": "The Sigmoid (logistic) function maps any real number to a value between 0 and 1, making it suitable for representing probability: σ(z) = 1 / (1 + e^(-z)). In Logistic Regression, z = wᵀx + b is the linear combination of inputs, and σ(z) gives the predicted probability of belonging to class 1. Decision boundary: σ(z) ≥ 0.5 → class 1.",
                "formula": "σ(z) = 1 / (1 + e^(−z))"
            },
            {
                "q": "List the model evaluation metrics for classification.",
                "a": "Classification metrics: (1) Accuracy = (TP+TN)/(TP+TN+FP+FN); (2) Precision = TP/(TP+FP); (3) Recall (Sensitivity) = TP/(TP+FN); (4) F1-Score = 2×(Precision×Recall)/(Precision+Recall); (5) ROC-AUC curve; (6) Confusion Matrix. For regression: MSE, RMSE, MAE, R².",
                "formula": "F1 = 2 × (P × R) / (P + R)"
            },
        ]
    },
    {
        "title": "UNIT 4 – CLUSTERING AND ENSEMBLE LEARNING",
        "questions": [
            {
                "q": "What is meant by Boosting?",
                "a": "Boosting is an ensemble learning technique that combines multiple weak learners (models slightly better than random) sequentially. Each new learner focuses on correcting the errors of the previous one by assigning higher weights to misclassified samples. Examples: AdaBoost, Gradient Boosting, XGBoost. Final prediction uses weighted voting.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q1 Unit 4)"
            },
            {
                "q": "Define Unsupervised Learning.",
                "a": "Unsupervised Learning is a type of machine learning where the model learns patterns from unlabelled data without any predefined output or target variable. It discovers hidden structure (clusters, distributions, associations) autonomously. Examples: K-Means Clustering, DBSCAN, PCA (dimensionality reduction), Autoencoders, Gaussian Mixture Models.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q2 Unit 4)"
            },
            {
                "q": "Classify the types of Ensemble Learning Techniques.",
                "a": "Ensemble Learning types: (1) Bagging – parallel training on bootstrap samples, reduces variance (Random Forest); (2) Boosting – sequential training, reduces bias (AdaBoost, XGBoost); (3) Stacking – trains a meta-learner on outputs of base learners; (4) Voting – combines predictions by majority vote (hard) or probability averaging (soft).",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q3 Unit 4)"
            },
            {
                "q": "Mention the purpose of K-Means Clustering.",
                "a": "K-Means Clustering partitions a dataset of n points into K non-overlapping clusters such that each point belongs to the cluster with the nearest centroid. Purpose: (1) Customer segmentation; (2) Image compression; (3) Document clustering; (4) Anomaly detection; (5) Data preprocessing before classification. Minimises within-cluster sum of squared distances.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q4 Unit 4)"
            },
            {
                "q": "State the concept of voting in ensemble methods.",
                "a": "Voting is an ensemble technique combining predictions from multiple models. Hard Voting: each model casts one vote for a class; the majority class wins. Soft Voting: average the predicted probabilities from all models and select the class with the highest average probability. Soft voting typically performs better when models output probabilities.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q7)"
            },
            {
                "q": "What is the Expectation-Maximization (EM) Algorithm? How is it used in clustering?",
                "a": "EM is an iterative algorithm for finding maximum likelihood estimates with latent (hidden) variables. E-step: compute expected value of log-likelihood given current parameters; M-step: update parameters to maximise expected log-likelihood. In clustering (Gaussian Mixture Models), E-step assigns soft cluster memberships; M-step updates cluster means, variances, and mixing coefficients.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q8)"
            },
            {
                "q": "What is the Elbow Method for choosing K in K-Means?",
                "a": "The Elbow Method plots the Within-Cluster Sum of Squares (WCSS) or inertia against different values of K. As K increases, WCSS decreases. The 'elbow point' is where the rate of decrease sharply slows — this K value is chosen as optimal. Beyond the elbow, additional clusters provide diminishing improvements in WCSS.",
                "pyq": None
            },
            {
                "q": "Differentiate Clustering and Classification.",
                "a": "Classification is supervised — it uses labelled data to learn a mapping from inputs to predefined class labels. Clustering is unsupervised — it groups data into clusters based on similarity without predefined labels. Classification predicts labels for new data; clustering discovers natural groupings. Example: Email classification (supervised) vs customer segmentation (unsupervised).",
                "pyq": None
            },
            {
                "q": "What is Bagging in ensemble learning?",
                "a": "Bagging (Bootstrap Aggregating) trains multiple base models independently in parallel, each on a different bootstrap sample (random sample with replacement) of training data. Predictions are combined by majority voting (classification) or averaging (regression). Bagging reduces variance and prevents overfitting. Random Forest is the most popular bagging algorithm.",
                "pyq": None
            },
            {
                "q": "Define Gaussian Process.",
                "a": "A Gaussian Process (GP) is a collection of random variables, any finite number of which have a joint Gaussian (normal) distribution. It is fully specified by a mean function m(x) and covariance (kernel) function k(x, x'). GPs are used as non-parametric probabilistic models for regression and classification, providing uncertainty estimates along with predictions.",
                "formula": "f(x) ~ GP(m(x), k(x,x'))"
            },
            {
                "q": "What is Stacking in ensemble learning?",
                "a": "Stacking (Stacked Generalisation) trains multiple heterogeneous base learners on the original training data and uses their predictions as input features to train a meta-learner (second-level model). The meta-learner learns how to best combine the base learners' outputs. It generally achieves better performance than individual base models.",
                "pyq": None
            },
            {
                "q": "What are the performance factors influencing the K-Nearest Neighbour (KNN) algorithm?",
                "a": "KNN performance factors: (1) Value of K — small K causes overfitting, large K causes underfitting; (2) Distance metric — Euclidean, Manhattan, Minkowski; (3) Feature scaling — KNN is distance-based, so normalisation is critical; (4) Dimensionality — 'curse of dimensionality' reduces effectiveness; (5) Dataset size — KNN is computationally expensive for large datasets.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q5 Unit 4)"
            },
        ]
    },
    {
        "title": "UNIT 5 – ARTIFICIAL NEURAL NETWORKS",
        "questions": [
            {
                "q": "What is meant by Artificial Neural Networks (ANN)?",
                "a": "An Artificial Neural Network is a computational model inspired by the biological neural network of the human brain. It consists of interconnected layers of nodes (neurons): an input layer, one or more hidden layers, and an output layer. Neurons communicate through weighted connections. ANNs learn by adjusting weights during training using backpropagation.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q6 Unit 4/5)"
            },
            {
                "q": "Explain Stochastic Gradient Descent (SGD).",
                "a": "SGD is a variant of Gradient Descent that updates model parameters using the gradient computed from a single randomly selected training sample (or a small mini-batch) at each iteration, instead of the entire dataset. Update rule: θ := θ − α ∇J(θ; xi, yi). SGD is faster and can escape local minima due to its noisy gradient estimates.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q7 Unit 5)",
                "formula": "θ := θ − α × ∇J(θ; xi, yi)"
            },
            {
                "q": "Define Shallow Networks.",
                "a": "A Shallow Network is an artificial neural network with only one hidden layer between the input and output layers. It can approximate any continuous function (Universal Approximation Theorem) but may require an exponentially large number of neurons. Deep networks (multiple hidden layers) are more efficient in learning complex representations.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q8 Unit 5)"
            },
            {
                "q": "List the types of Activation Functions.",
                "a": "Activation function types: (1) Sigmoid: σ(z) = 1/(1+e^(-z)), range (0,1); (2) Tanh: (e^z − e^(-z))/(e^z + e^(-z)), range (−1,1); (3) ReLU: max(0, z); (4) Leaky ReLU: max(0.01z, z); (5) Softmax: e^zi / Σe^zj (multi-class output); (6) Linear: f(z) = z (regression output).",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q9 Unit 5)"
            },
            {
                "q": "Define Unit Saturation in neural networks.",
                "a": "Unit saturation occurs when a neuron's activation function outputs values in the flat region of the curve, causing gradients to become very small (vanishing gradient problem). Sigmoid and Tanh are prone to saturation for large positive or negative inputs. ReLU avoids saturation for positive inputs but suffers from the 'dying ReLU' problem for negative inputs.",
                "pyq": "★ Previous Year Question (Aiml.pdf – Part A, Q10 Unit 5)"
            },
            {
                "q": "What is the purpose of weight initialisation in training neural networks?",
                "a": "Weight initialisation sets the initial values of network weights before training. Poor initialisation causes vanishing or exploding gradients. Good methods: Xavier/Glorot initialisation (for Sigmoid/Tanh): W ~ N(0, 2/(nin+nout)); He initialisation (for ReLU): W ~ N(0, 2/nin). Proper initialisation ensures faster convergence and stable training.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q9)",
                "formula": "Xavier: W ~ N(0, 2/(n_in + n_out))"
            },
            {
                "q": "Assess the importance of tuning learning rates in training deep networks.",
                "a": "Learning rate α controls the step size in gradient descent. Too large α: overshooting — the model diverges. Too small α: very slow convergence. Optimal α: fast convergence to a good minimum. Techniques: Learning Rate Scheduling (decay over epochs), Adaptive methods (Adam, RMSprop, Adagrad), Warm-up strategies. Learning rate is the most critical hyperparameter.",
                "pyq": "★ Previous Year Question (April/May 2025 – Part A, Q10)"
            },
            {
                "q": "What is Batch Normalisation?",
                "a": "Batch Normalisation normalises the inputs to each layer by computing the mean and variance of each mini-batch, then scaling and shifting: x_norm = (x − μ_B) / sqrt(σ²_B + ε); y = γ × x_norm + β, where γ and β are learnable parameters. It reduces internal covariate shift, enables higher learning rates, and acts as a regulariser.",
                "formula": "x̂ = (x − μ_B) / √(σ²_B + ε);  y = γx̂ + β"
            },
            {
                "q": "What is Dropout regularisation?",
                "a": "Dropout is a regularisation technique that randomly deactivates (sets to zero) a fraction p of neurons during each training step, forcing the network to learn redundant representations. At test time, all neurons are active but outputs are scaled by (1−p). It prevents co-adaptation of neurons and effectively trains an ensemble of sub-networks.",
                "pyq": None,
                "formula": "Keep probability: (1 − p)"
            },
            {
                "q": "Differentiate L1 and L2 Regularisation.",
                "a": "L1 (Lasso): adds λ Σ|wi| to the loss function, driving some weights exactly to zero — promotes sparse models and feature selection. L2 (Ridge): adds λ Σwi² to the loss, shrinking weights toward zero but rarely to exactly zero — prevents overfitting. L1 for sparse solutions; L2 for small, distributed weights.",
                "formula": "L1: J + λΣ|w|   |   L2: J + λΣw²"
            },
            {
                "q": "What is overfitting and underfitting?",
                "a": "Overfitting: model learns training data too well (including noise), resulting in poor generalisation to unseen data — high training accuracy, low test accuracy. Underfitting: model is too simple to capture the underlying pattern — low training and test accuracy. Solutions for overfitting: regularisation, dropout, early stopping, more data. For underfitting: increase model complexity.",
                "pyq": None
            },
            {
                "q": "What is Forward Propagation in ANN?",
                "a": "Forward Propagation is the process of computing the output of a neural network by passing input data forward through the layers. For each layer l: z[l] = W[l] × a[l-1] + b[l]; a[l] = activation(z[l]). Starting from input layer to output layer. The final output a[L] gives the network's prediction, which is compared to the target using the loss function.",
                "formula": "z = Wx + b;  a = σ(z)"
            },
            {
                "q": "What is Backpropagation?",
                "a": "Backpropagation computes gradients of the loss function with respect to each weight in the network using the chain rule of calculus, propagating error backwards from output to input layer. Weight update: W := W − α × (∂L/∂W). It enables efficient gradient computation for training deep neural networks using gradient descent.",
                "formula": "W := W − α × ∂L/∂W"
            },
        ]
    }
]

# Quick revision section
QUICK_REVISION = [
    ("f(n) = g(n) + h(n)", "A* evaluation function: g(n)=cost from start, h(n)=heuristic estimate to goal"),
    ("P(H|E) = P(E|H)P(H)/P(E)", "Bayes' Theorem"),
    ("σ(z) = 1/(1+e^(−z))", "Sigmoid activation / Logistic function"),
    ("Margin = 2/||w||", "SVM margin between support vectors"),
    ("J = −[y log(ŷ) + (1−y)log(1−ŷ)]", "Binary cross-entropy loss (Logistic Regression)"),
    ("z = Wx + b; a = σ(z)", "ANN forward propagation"),
    ("θ := θ − α∇J(θ)", "Gradient Descent weight update"),
    ("L1: λΣ|w|  |  L2: λΣw²", "Regularisation penalty terms"),
    ("x̂ = (x−μ)/√(σ²+ε)", "Batch Normalisation formula"),
    ("WCSS = Σ Σ ||xi − ck||²", "K-Means objective (within-cluster sum of squares)"),
    ("P(C|X) ∝ P(C)∏P(Xi|C)", "Naïve Bayes classification rule"),
    ("RBF Kernel: exp(−||x−z||²/2σ²)", "SVM Gaussian/RBF kernel function"),
]


# ─── BUILDER ──────────────────────────────────────────────────────────────────

from pdf_common import NumberedCanvas

class PartACanvas(NumberedCanvas):
    _custom_header = "22CSPC601 – AI & ML | PART A (2-MARK QUESTIONS & ANSWERS)"

def build_pdf():
    doc = SimpleDocTemplate(
        OUTPUT_PATH,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title="22CSPC601 Part A – 2 Mark Questions",
        author="AI/ML Exam Prep"
    )
    S = make_styles()
    story = []

    # ── COVER PAGE ─────────────────────────────────────────────────────────────
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("P.A. COLLEGE OF ENGINEERING AND TECHNOLOGY", S['cover_sub']))
    story.append(Paragraph("(Affiliated to Anna University, Chennai)", S['cover_label']))
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1a237e')))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("22CSPC601", S['cover_title']))
    story.append(Paragraph("ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING", S['cover_title']))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("PART A – 2 MARK QUESTIONS AND ANSWERS", ParagraphStyle(
        'ct2', fontSize=15, alignment=TA_CENTER, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#bf360c'), leading=20
    )))
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1a237e')))
    story.append(Spacer(1, 1*cm))

    info = [
        ["Subject Code:", "22CSPC601"],
        ["Regulation:", "2022"],
        ["Semester:", "Sixth Semester"],
        ["Department:", "B.E. Computer Science and Engineering"],
        ["Examination:", "Anna University End Semester"],
        ["Pattern:", "Part A – 10 × 2 = 20 Marks"],
        ["Total Questions:", "60+ Questions (All Five Units)"],
    ]
    t = Table(info, colWidths=[5.5*cm, 10*cm])
    t.setStyle(TableStyle([
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME', (1,0), (1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (1,0), (1,-1), colors.HexColor('#263238')),
        ('ROWBACKGROUNDS', (0,0), (-1,-1), [colors.HexColor('#e8eaf6'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#c5cae9')),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph(
        "Based on Previous Year Question Papers | Anna University Pattern",
        S['cover_label']
    ))
    story.append(PageBreak())

    # ── TABLE OF CONTENTS ──────────────────────────────────────────────────────
    story.append(Paragraph("TABLE OF CONTENTS", S['toc_title']))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1a237e')))
    story.append(Spacer(1, 0.3*cm))
    toc_entries = [
        "Unit 1 – Problem Solving and Search",
        "Unit 2 – Probabilistic Reasoning",
        "Unit 3 – Supervised Machine Learning",
        "Unit 4 – Clustering and Ensemble Learning",
        "Unit 5 – Artificial Neural Networks",
        "Quick Revision – Key Formulas",
    ]
    for i, entry in enumerate(toc_entries, 1):
        story.append(Paragraph(f"{i}.  {entry}", S['toc_item']))
    story.append(PageBreak())

    # ── UNITS ──────────────────────────────────────────────────────────────────
    for unit_data in UNITS:
        # Unit heading with colored background
        story.append(Paragraph(unit_data["title"], S['unit_heading']))
        story.append(Spacer(1, 0.2*cm))

        for idx, item in enumerate(unit_data["questions"], 1):
            block = []
            block.append(Paragraph(f"Q{idx}. {item['q']}", S['question']))
            block.append(Paragraph(f"Ans: {item['a']}", S['answer']))
            if item.get('formula'):
                block.append(Paragraph(f"Formula: {item['formula']}", S['formula']))
            if item.get('pyq'):
                block.append(Paragraph(item['pyq'], S['pyq_tag']))
            block.append(HRFlowable(width="100%", thickness=0.3, color=colors.HexColor('#cfd8dc')))
            story.append(KeepTogether(block))
            story.append(Spacer(1, 0.15*cm))

        story.append(PageBreak())

    # ── QUICK REVISION ─────────────────────────────────────────────────────────
    story.append(Paragraph("QUICK REVISION – KEY FORMULAS AND DEFINITIONS", S['unit_heading']))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Memorise these formulas and definitions for fast recall in the examination:",
        S['note']
    ))
    story.append(Spacer(1, 0.2*cm))

    qr_data = [["Formula / Rule", "Description"]] + [[f, d] for f, d in QUICK_REVISION]
    qr_table = Table(qr_data, colWidths=[7.5*cm, 9*cm])
    qr_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#e8f5e9'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b0bec5')),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0,1), (0,-1), colors.HexColor('#1b5e20')),
    ]))
    story.append(qr_table)
    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph(
        "Note: Questions marked ★ are confirmed previous-year questions from uploaded papers. "
        "All other questions are high-priority practice questions based on Anna University examination patterns.",
        S['note']
    ))

    doc.build(story, canvasmaker=PartACanvas)
    print(f"Part A PDF generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    build_pdf()

import re

refs = [
    "Starner, T. and Pentland, A. (1995) ‘Visual Recognition of American Sign Language Using Hidden Markov Models’, Proc. IEEE International Workshop on Automatic Face and Gesture Recognition, pp. 189–194.",
    "Hochreiter, S. and Schmidhuber, J. (1997) ‘Long Short-Term Memory’, Neural Computation, Vol. 9, No. 8, pp. 1735–1780.",
    "Breiman, L. (2001) ‘Random Forests’, Machine Learning, Vol. 45, No. 1, pp. 5–32.",
    "Ong, S.C. and Ranganath, S. (2005) ‘Automatic Sign Language Analysis: A Survey and the Future beyond Lexical Meaning’, IEEE Transactions on Pattern Analysis and Machine Intelligence, Vol. 27, No. 6, pp. 873–891.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V. and Duchesnay, E. (2011) ‘Scikit-learn: Machine Learning in Python’, Journal of Machine Learning Research, Vol. 12, pp. 2825–2830.",
    "Cho, K., van Merrienboer, B., Gulcehre, C., Bahdanau, D., Bougares, F., Schwenk, H. and Bengio, Y. (2014) ‘Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation’, arXiv preprint arXiv:1406.1078, pp. 1–15.",
    "Chung, J., Gulcehre, C., Cho, K. and Bengio, Y. (2014) ‘Empirical Evaluation of Gated Recurrent Units on Sequence Modeling’, arXiv preprint arXiv:1412.3555, pp. 1–9.",
    "Zaki, M.M. and Shaheen, S.I. (2015) ‘Sign Language Recognition using a Combination of Vision Based Features and Machine Learning Techniques’, Expert Systems with Applications, Vol. 42, No. 1, pp. 280–288.",
    "Rekha, S., Gautham, K. and Vamshi, D. (2016) ‘Indian Sign Language Recognition System using Hybrid Texture Descriptors and Neural Networks’, Procedia Computer Science, Vol. 89, pp. 784–791.",
    "Koller, O., Zargaran, S., Ney, H. and Bowden, R. (2017) ‘Deep Sign: Hybrid CNN-HMM for Continuous Sign Language Recognition’, Proc. British Machine Vision Conference (BMVC), pp. 1–12.",
    "Bai, S., Kolter, J.Z. and Koltun, V. (2018) ‘An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling’, arXiv preprint arXiv:1803.01271, pp. 1–14.",
    "Lugaresi, C., Tang, J., Nash, H., McClanahan, C., Uboweja, E., Hays, M., Zhang, F., Wang, C.-L., Yong, L.C. and Grundmann, M. (2019) ‘MediaPipe: A Framework for Building Perception Pipelines’, arXiv preprint arXiv:1906.08172, pp. 1–11.",
    "Li, D., Rodriguez, C., Yu, X. and Li, H. (2020) ‘Word-Level Deep Sign Language Recognition from Video: A New Large-Scale Dataset and Methods Comparison’, Proc. IEEE/CVF Winter Conference on Applications of Computer Vision (WACV), pp. 1459–1469.",
    "Rastgoo, R., Kiani, K. and Escalera, S. (2020) ‘Sign Language Recognition: A Systematic Review of Hand Gesture and Sign Language Recognition Methods’, Applied Soft Computing, Vol. 90, pp. 106153.",
    "Zhang, F., Bazarevsky, V., Vakunov, A., Tkachenka, A., Sung, C., Chang, C.-L. and Grundmann, M. (2020) ‘MediaPipe Hands: On-Device Real-Time Hand Tracking’, arXiv preprint arXiv:2006.10214, pp. 1–8.",
    "Albanie, S., Varol, G., Momeni, L., Afouras, T., Chung, J.S., Fox, N. and Zisserman, A. (2021) ‘BSL-1K: Large-scale Signing Video Dataset for British Sign Language’, Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 1–11.",
    "Kumar, N. and Sharma, R. (2021) ‘A Comprehensive Evaluation of Deep Models and Optimizers for Indian Sign Language Recognition’, Global Transitions Proceedings, Vol. 2, No. 2, pp. 200–208.",
    "World Health Organization (WHO) (2021) ‘World Report on Hearing’, Geneva: World Health Organization, License: CC BY-NC-SA 3.0 IGO, pp. 1–250.",
    "Adaloglou, N., Chatzis, T., Papastratis, I., Stergioulas, A., Papadopoulos, G.T., Zacharaki, E.I. and Daras, P. (2022) ‘A Comprehensive Study on Deep Learning-Based Methods for Sign Language Recognition’, IEEE Transactions on Multimedia, Vol. 24, pp. 1750–1762.",
    "Halder, A. and Tayade, A. (2022) ‘Real-Time Indian Sign Language Recognition using MediaPipe and Machine Learning’, International Journal of Advanced Computer Science and Applications, Vol. 13, No. 5, pp. 638–644.",
    "Katoch, S., Singh, V. and Tiwary, U.S. (2022) ‘Indian Sign Language Recognition System using SURF with SVM and CNN’, Array, Vol. 14, pp. 100141.",
    "Subramanian, B., Deepalakshmi, P. and Nagarajan, P. (2022) ‘An Integrated MediaPipe-Optimized GRU Model for Indian Sign Language Recognition’, Scientific Reports, Vol. 12, No. 1, pp. 11998.",
    "Sharma, P. and Anand, S. (2023) ‘Indian Sign Language (ISL) Recognition And Translation using Mediapipe and LSTM’, Proc. IEEE World Conf. Communication & Computing (WCONF 2023), pp. 1–6.",
    "Soni, S. and Rastogi, A. (2023) ‘Two-Handed Continuous Indian Sign Language Recognition using Spatial-Temporal Graph Convolutional Networks’, Expert Systems with Applications, Vol. 228, pp. 120421.",
    "Wadhawan, A. and Kumar, P. (2023) ‘Sign Language Recognition for Indian Sign Language: A Comprehensive Survey and Framework’, ACM Computing Surveys, Vol. 55, No. 8, pp. 1–39.",
    "Gupta, R., Sharma, P. and Bansal, A. (2024) ‘Lightweight Multimodal Gesture-to-Speech Assistive Architecture using ONNX Runtime’, IEEE Transactions on Human-Machine Systems, Vol. 54, No. 3, pp. 312–323.",
    "Patel, M., Joshi, D. and Shah, M. (2024) ‘An Empirical Benchmark of Deep Sequence Models for Indian Sign Language Translation on Edge Devices’, Multimedia Tools and Applications, Vol. 83, No. 12, pp. 35211–35235.",
    "Leiva, V., Rahman, M.Z.U., Akbar, M.A., Castro, C., Huerta, M. and Riaz, M.T. (2025) ‘A Real-Time Intelligent System Based on Machine-Learning Methods for Improving Communication in Sign Language’, IEEE Access, Vol. 13, pp. 1–19.",
    "Singh, A. and Verma, K. (2025) ‘Isolated Indian Sign Language Recognition with Multihead Attention Transformer Based Network and MediaPipe’s Landmarks’, Journal of Visual Communication and Image Representation, Vol. 98, pp. 104012.",
    "Varanasi, A.B., Gupta, R. and Chanda, S. (2026) ‘Isolated Sign Language Recognition via MediaPipe Landmarks: A Case Study On Indian Sign Language’, Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR) Workshops, pp. 1–9."
]

years = [int(re.search(r'\((\d{4})\)', r).group(1)) for r in refs]
is_sorted = (years == sorted(years))

print(f"Total references: {len(refs)}")
print(f"Chronological years: {years}")
print(f"Strictly sorted: {is_sorted}")

forbidden = ['what', 'when', 'where', 'they', 'you', 'this project']
found_forbidden = []
for i, r in enumerate(refs, 1):
    for f in forbidden:
        if re.search(rf'\b{f}\b', r, re.I):
            found_forbidden.append((i, f, r))
    if re.search(r'\bI\b', r):
        # Ignore initials like S.I.
        words = re.findall(r'\b[A-Za-z]+\b', r)
        if 'I' in words:
            # check if not Roman numeral (like Vol. I or Part I) or initial
            found_forbidden.append((i, 'I', r))

print(f"Forbidden words found: {len(found_forbidden)}")
for item in found_forbidden:
    print(item)

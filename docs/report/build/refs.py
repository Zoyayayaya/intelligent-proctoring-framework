"""Reference list and abbreviation table (shared, no document order)."""

from model import DOC

ABBREVIATIONS = [
    ("ASR", "Automatic speech recognition"),
    ("AUC", "Area under the receiver operating characteristic curve"),
    ("CER", "Character error rate"),
    ("COCO", "Common Objects in Context dataset"),
    ("CPU", "Central processing unit"),
    ("EMA", "Exponential moving average"),
    ("FAR", "False acceptance rate"),
    ("FPS", "Frames per second"),
    ("FRR", "False rejection rate"),
    ("HOG", "Histogram of oriented gradients"),
    ("IoU", "Intersection over union"),
    ("MAD", "Median absolute deviation"),
    ("mAP", "Mean average precision"),
    ("MJPEG", "Motion JPEG"),
    ("NMS", "Non-maximum suppression"),
    ("ROC", "Receiver operating characteristic"),
    ("RSS", "Resident set size"),
    ("VAD", "Voice activity detection"),
    ("WER", "Word error rate"),
    ("YOLO", "You Only Look Once object detector"),
]

REFERENCES = [
    "Atoum, Y., Chen, L., Liu, A. X., Hsu, S. D. H., & Liu, X. (2017). Automated "
    "online exam proctoring. IEEE Transactions on Multimedia, 19(7), 1609-1624. "
    "https://doi.org/10.1109/TMM.2017.2656064",
    "Nigam, A., Pasricha, R., Singh, T., & Churi, P. (2021). A systematic review "
    "on AI-based proctoring systems: Past, present and future. Education and "
    "Information Technologies, 26(5), 6421-6445. "
    "https://doi.org/10.1007/s10639-021-10597-x",
    "Naveen, A. K. (2025). AutoOEP: A multi-modal framework for online exam "
    "proctoring (arXiv:2509.10887; withdrawn preprint). arXiv. "
    "https://doi.org/10.48550/arXiv.2509.10887",
    "Kartynnik, Y., Ablavatski, A., Grishchenko, I., & Grundmann, M. (2019). "
    "Real-time facial surface geometry from monocular video on mobile GPUs "
    "(arXiv:1907.06724). In CVPR Workshop on Computer Vision for Augmented and "
    "Virtual Reality.",
    "Bochkovskiy, A., Wang, C.-Y., & Liao, H.-Y. M. (2020). YOLOv4: Optimal "
    "speed and accuracy of object detection (arXiv:2004.10934). arXiv. "
    "https://doi.org/10.48550/arXiv.2004.10934",
    "Redmon, J., & Farhadi, A. (2018). YOLOv3: An incremental improvement "
    "(arXiv:1804.02767). arXiv. https://doi.org/10.48550/arXiv.1804.02767",
    "Soukupova, T., & Cech, J. (2016). Real-time eye blink detection using facial "
    "landmarks. In 21st Computer Vision Winter Workshop (CVWW 2016), 1-8.",
    "King, D. E. (2009). Dlib-ml: A machine learning toolkit. Journal of Machine "
    "Learning Research, 10, 1755-1758.",
    "Schroff, F., Kalenichenko, D., & Philbin, J. (2015). FaceNet: A unified "
    "embedding for face recognition and clustering. In Proceedings of the IEEE "
    "Conference on Computer Vision and Pattern Recognition (CVPR), 815-823. "
    "https://doi.org/10.1109/CVPR.2015.7298682",
    "He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for "
    "image recognition. In Proceedings of the IEEE Conference on Computer Vision "
    "and Pattern Recognition (CVPR), 770-778. "
    "https://doi.org/10.1109/CVPR.2016.90",
    "Zhang, X., Sugano, Y., Fritz, M., & Bulling, A. (2017). It's written all "
    "over your face: Full-face appearance-based gaze estimation. In Proceedings "
    "of the IEEE Conference on Computer Vision and Pattern Recognition Workshops "
    "(CVPRW).",
    "Murphy-Chutorian, E., & Trivedi, M. M. (2009). Head pose estimation in "
    "computer vision: A survey. IEEE Transactions on Pattern Analysis and "
    "Machine Intelligence, 31(4), 607-626. "
    "https://doi.org/10.1109/TPAMI.2008.106",
    "Picard, R. W. (1997). Affective Computing. MIT Press.",
    "Cassell, J. (2000). Embodied conversational interface agents. "
    "Communications of the ACM, 43(4), 70-78. "
    "https://doi.org/10.1145/332051.332075",
    "Google AI Edge. (n.d.). MediaPipe Face Mesh. Retrieved December 2026, from "
    "https://github.com/google-ai-edge/mediapipe/wiki/MediaPipe-Face-Mesh",
    "OpenCV. (n.d.). Deep Neural Networks (dnn module). Retrieved December 2026, "
    "from https://docs.opencv.org/4.x/d6/d0f/group__dnn.html",
    "Uberi. (n.d.). SpeechRecognition: Library for performing speech recognition. "
    "Retrieved December 2026, from https://pypi.org/project/SpeechRecognition/",
    "Three.js. (n.d.). Three.js documentation. Retrieved December 2026, from "
    "https://threejs.org/docs/",
    "MongoDB. (n.d.). MongoDB documentation. Retrieved December 2026, from "
    "https://www.mongodb.com/docs/",
    "Pallets Projects. (n.d.). Flask documentation. Retrieved December 2026, from "
    "https://flask.palletsprojects.com/",
]


def emit_references():
    from model import DOC
    DOC.append(("references_intro", None))
    for i, ref in enumerate(REFERENCES, 1):
        DOC.append(("reference", i, ref))

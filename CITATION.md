# Citation

## Academic Paper

This project is based on the research published in:

**Automated assessment of laparoscopic pattern cutting skills using computer vision and deep learning**

*Surgery* (2025)

**DOI**: [10.1016/j.surg.2025.05.039](https://doi.org/10.1016/j.surg.2025.05.039)

**Journal Article**: https://www.surgjournal.com/article/S0039-6060(25)00392-7/abstract

### Abstract Summary

Pattern cutting assessment in Fundamentals of Laparoscopic Surgery (FLS) currently relies on manual measurement, which can be time-consuming and prone to variability and human error. This research developed a machine learning-enhanced computer vision system that analyzes digital images of cut specimens, comparing them against predefined circular targets using a YOLO-based deep learning model trained on synthetic data for specimen segmentation, complemented by comprehensive error analysis.

### Key Results

- **Accuracy**: 98.32% on synthetic test samples
- **Mean Absolute Error**: 34.7 mm²
- **Method**: YOLO-based deep learning model
- **Training**: Synthetic data generation for model training
- **Application**: Automated assessment for FLS pattern cutting tasks

### BibTeX Citation

```bibtex
@article{fls2025automated,
  title={Automated assessment of laparoscopic pattern cutting skills using computer vision and deep learning},
  journal={Surgery},
  year={2025},
  doi={10.1016/j.surg.2025.05.039},
  url={https://www.surgjournal.com/article/S0039-6060(25)00392-7/abstract}
}
```

## Related Research

Additional research in automated surgical skills assessment:

1. **Automated assessment of simulated laparoscopic surgical skill performance using deep learning**
   - *Scientific Reports* (2025)
   - [Link](https://www.nature.com/articles/s41598-025-96336-5)
   - [PubMed](https://pubmed.ncbi.nlm.nih.gov/40253514/)
   - Introduces Laparoscopic Surgical Performance Dataset (LSPD)

2. **Towards the Development of an Automated Assessment System**
   - Acta Polytechnica Hungarica
   - [PDF Link](https://acta.uni-obuda.hu/Mohaidat_Fathabadi_Alkhamaiseh_Grantner_Shebrain_AbdelQader_150.pdf)

## Citing This Implementation

If you use this software in your research, please cite both the original paper and this implementation:

```bibtex
@software{fls_gauze_validation_tool,
  title={FLS Gauze Cut Validation Tool},
  author={Uyguroglu, Fuat},
  institution={Cyprus International University},
  year={2025},
  url={https://github.com/fuyguroglu/FLS-Gauze-Cut-Validation-Tool},
  note={Implementation of automated laparoscopic pattern cutting assessment}
}
```

## License

This implementation is released under the MIT License. See [LICENSE](LICENSE) for details.

## Acknowledgments

We acknowledge the original research that established the methodology implemented in this tool. This software provides a practical implementation for clinical and educational use in surgical training environments.

## Author

**Fuat Uyguroglu**
Cyprus International University

GitHub: [@fuyguroglu](https://github.com/fuyguroglu)

## Contact

For questions about the research methodology, please refer to the original publication.

For questions about this software implementation, please open an issue on the [GitHub repository](https://github.com/fuyguroglu/FLS-Gauze-Cut-Validation-Tool).

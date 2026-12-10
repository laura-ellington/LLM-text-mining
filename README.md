<h1 align="center">
    LLM-text-mining
</h1>

<h4 align="center">Automated extraction of structured data from scientific literature using LLMs</h4>

<p align="center">
    <a href="#key-features">key features</a> •
    <a href="#installation">installation</a> •
    <a href="#workflow">workflow</a> •
    <a href="#usage">usage</a> •
    <a href="#citation">citation</a> •
    <a href="#acknowledgements">acknowledgements</a> •
    <a href="#license">license</a>
</p>

<br>

## key features

<table>
<tr>
<td>

`LLM-text-mining` is a workflow for automated extraction of structured data 
from scientific literature using large language models (LLMs), demonstrated 
on the field of porous liquids.

</td>
</tr>

<tr>
<td>

<img src="./figures/workflow.png" alt="workflow" width="2000">

</td>
</tr>

<tr>
<td>

* **multi-publisher support** -- parse HTML/XML articles from major scientific 
publishers including ACS, Elsevier, Springer, Wiley, Nature, RSC, Frontiers,
T&F, MDPI
* **customizable extraction** -- define your own JSON schema to specify the 
data fields to extract (e.g., melting point, synthesis conditions, material 
properties)
* **batch processing** -- leverage OpenAI's batch API for efficient, 
cost-effective processing of large document collections
* **structured output** -- extract data directly into structured JSON format 
for seamless database integration

</td>
</tr>
</table>

## installation

```bash
git clone https://github.com/laura-ellington/LLM-text-mining.git
cd LLM-text-mining
conda env create --file environment.yml
conda activate LLM_text_mining
```

Install the LimeSoup parser:

```bash
git clone https://github.com/CederGroupHub/LimeSoup.git
# in LimeSoup/setup.py, change line 18 to 'lxml==6.0.1’
cd LimeSoup
pip install .
cd ..
```

### reproducing paper figures (optional)

The figures in the paper can be regenerated with `PLdb_SI/plots_for_paper_figures.ipynb`.
This uses a separate, lightweight environment and does not need the extraction workflow installed:

```bash
conda env create --file PLdb_SI/environment_figures.yml
conda activate LLM_text_mining_figures
jupyter lab PLdb_SI/plots_for_paper_figures.ipynb
```

## workflow

The extraction workflow consists of the following steps:

| Step | Script | Description |
|------|--------|-------------|
| 0 | `article_to_json.py` | Convert HTML/XML articles to JSON format |
| 1 | `00_json_schema_to_string.py` | Convert JSON schema to string format |
| 2 | `0_create_batch_input_jsonl.py` | Create batch input JSONL file |
| 3 | `1_batch_input.py` | Submit batch to OpenAI API |
| 4 | `2_batch_status.py` | Check batch processing status |
| 5 | `3_batch_retrieve.py` | Retrieve completed batch results |
| 6 | `4_output_manipulation.py` | Process and format output data |

To cancel a batch, use `5_batch_cancel.py`.

## usage

### preparing your data

1. Place your articles in the `papers/html/` folder in HTML or XML format 
(`.html` or `.txt` extension)
2. For traceability, name files by DOI with hyphens replacing `/`, e.g., 
`12.345/abc678` becomes `12.345-abc678.txt`

### customizing extraction

1. Define your JSON schema in `batches/json_schema/` to specify the data 
fields to extract
2. Write your extraction prompt in `batches/prompts/` (format: `prompt_N.txt`, 
content starting on line 2)

### running the workflow

Execute the scripts in order (0-6) as listed in the workflow section above.

## citation

If you use this code in a publication or derivative work, please cite our paper:

> Author et al. (2025), "Title", Journal Name, DOI: xx.xxxx/xxxx

## acknowledgements

This workflow was developed by Laura Ellington with supervision from Dr Austin Mroz and Prof Kim Jelfs and consultation with Dr Rebecca Greenaway. The code to parse scientific articles was written by Piotr Toka and makes use of [LimeSoup](https://github.com/CederGroupHub/LimeSoup) for 
parsing scientific articles from multiple publishers.

## license

This project is released under the MIT License. See the [LICENSE](LICENSE) 
file for details.

We welcome academic and research use. For commercial use, please contact us.

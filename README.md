# LLM-text-mining
Automated extraction of data from HTML/XML files using LLMs, demonstrated on porous liquids.

## Functionality
- works for XYZ publishers
- can start from HTML/XML papers (or JSON if you match example formatting)
- tailor the workflow to your field; write your own JSON schema to dictate the data to be extracted (e.g. melting point)

## Installation

Run the following in terminal (tested in Git Bash on Windows only):
1. git clone https://github.com/laura-ellington/LLM-text-mining.git
2. cd LLM-text-mining
3. conda env create --file environment.yml
4. conda activate LLM_text_mining
5. git clone https://github.com/CederGroupHub/LimeSoup.git 
6. in LimeSoup/setup.py, change line 18 to 'lxml==6.0.1’
7. cd LimeSoup
8. pip install .

Now you're ready to use the workflow!

## Workflow
0. make sure your articles are available in the folder 'papers/html', in either html or xml format as .html or .txt. For traceability, suggest you name them by DOI with hyphens to replace '/', e.g.: 12.345/abc678 becomes 12.345-abc678.txt.
0. save a straighforward prompt in batches/prompts in the format prompt_3.txt, starting on line 2
1. article_to_json
2. 00_json_schema_to_string
3. 0_create_batch_input
4. 1_batch_input
5. 2_batch_status
6. 3_batch_retrieve
7. 4_output_manipulation

Should you need to cancel the extraction of a batch for any reason, use 5_batch_cancel.

Don't edit extractor_tools, section_extractor, to_json, or utils_6 unless you are intending to change the workflow functionality.

## License
This code is licensed under the MIT License.

If you use this code in a publication or derivative work, please cite our paper:
> Your Name et al. (2025), "Title", Journal Name, DOI: xx.xxxx/xxxx

We welcome academic and research use. For commercial use, please contact us.

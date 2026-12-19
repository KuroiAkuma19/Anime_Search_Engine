import os
import zipfile
import xml.sax.saxutils as saxutils

def escape(text):
    return saxutils.escape(str(text))

# OOXML Helpers
def p(text="", bold=False, italic=False, size=24, align="left", space_before=0, space_after=120, line=276, color="111111"):
    align_xml = f'<w:jc w:val="{align}"/>' if align != "left" else ''
    b_xml = '<w:b/>' if bold else ''
    i_xml = '<w:i/>' if italic else ''
    return f"""<w:p>
  <w:pPr>
    {align_xml}
    <w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line}" w:lineRule="auto"/>
  </w:pPr>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      {b_xml}
      {i_xml}
      <w:sz w:val="{size}"/>
      <w:sz-cs w:val="{size}"/>
      <w:color w:val="{color}"/>
    </w:rPr>
    <w:t xml:space="preserve">{escape(text)}</w:t>
  </w:r>
</w:p>"""

def h1(title):
    return p(title, bold=True, size=32, space_before=280, space_after=120, color="111111")

def h2(title):
    return p(title, bold=True, size=26, space_before=200, space_after=100, color="222222")

def h3(title):
    return p(title, bold=True, italic=True, size=23, space_before=140, space_after=80, color="333333")

def body_p(text, space_after=120):
    return p(text, size=24, space_after=space_after, line=280, align="both")

def bullet_p(bold_prefix, text):
    return f"""<w:p>
  <w:pPr>
    <w:ind w:left="720" w:hanging="360"/>
    <w:spacing w:before="40" w:after="80" w:line="260" w:lineRule="auto"/>
  </w:pPr>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:sz w:val="24"/><w:sz-cs w:val="24"/>
    </w:rPr>
    <w:t xml:space="preserve">&#8226;  </w:t>
  </w:r>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:b/>
      <w:sz w:val="24"/><w:sz-cs w:val="24"/>
    </w:rPr>
    <w:t xml:space="preserve">{escape(bold_prefix)} </w:t>
  </w:r>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:sz w:val="24"/><w:sz-cs w:val="24"/>
    </w:rPr>
    <w:t xml:space="preserve">{escape(text)}</w:t>
  </w:r>
</w:p>"""

def code_box(code_text):
    lines = code_text.strip().split("\n")
    runs = []
    for idx, l in enumerate(lines):
        runs.append(f"""<w:p>
  <w:pPr>
    <w:shd w:val="clear" w:color="auto" w:fill="F4F4F2"/>
    <w:spacing w:before="20" w:after="20" w:line="220" w:lineRule="auto"/>
    <w:ind w:left="360" w:right="360"/>
  </w:pPr>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>
      <w:sz w:val="19"/><w:sz-cs w:val="19"/>
      <w:color w:val="222222"/>
    </w:rPr>
    <w:t xml:space="preserve">{escape(l)}</w:t>
  </w:r>
</w:p>""")
    return "\n".join(runs) + p("", space_after=100)

def page_break():
    return """<w:p><w:r><w:br w:type="page"/></w:r></w:p>"""

def table_xml(headers, rows, col_widths=None):
    if not col_widths:
        w_per = int(9360 / len(headers))
        col_widths = [w_per] * len(headers)
    
    xml = ['<w:tbl>',
           '<w:tblPr>',
           '  <w:tblW w:w="9360" w:type="dxa"/>',
           '  <w:jc w:val="center"/>',
           '  <w:tblBorders>',
           '    <w:top w:val="single" w:sz="6" w:space="0" w:color="888888"/>',
           '    <w:left w:val="none"/>',
           '    <w:bottom w:val="single" w:sz="6" w:space="0" w:color="888888"/>',
           '    <w:right w:val="none"/>',
           '    <w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0CECD"/>',
           '    <w:insideV w:val="none"/>',
           '  </w:tblBorders>',
           '  <w:tblCellMar>',
           '    <w:top w:w="120" w:type="dxa"/><w:bottom w:w="120" w:type="dxa"/>',
           '    <w:left w:w="160" w:type="dxa"/><w:right w:w="160" w:type="dxa"/>',
           '  </w:tblCellMar>',
           '</w:tblPr>',
           '<w:tblGrid>']
    for cw in col_widths:
        xml.append(f'  <w:gridCol w:w="{cw}"/>')
    xml.append('</w:tblGrid>')

    # Header Row
    xml.append('<w:tr>')
    xml.append('  <w:trPr><w:tblHeader/></w:trPr>')
    for idx, h in enumerate(headers):
        xml.append(f"""  <w:tc>
    <w:tcPr>
      <w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>
      <w:shd w:val="clear" w:color="auto" w:fill="E9E8E3"/>
    </w:tcPr>
    <w:p>
      <w:pPr><w:spacing w:before="60" w:after="60"/><w:jc w:val="center"/></w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
          <w:b/><w:sz w:val="22"/><w:sz-cs w:val="22"/>
        </w:rPr>
        <w:t xml:space="preserve">{escape(h)}</w:t>
      </w:r>
    </w:p>
  </w:tc>""")
    xml.append('</w:tr>')

    # Data Rows
    for r_idx, row in enumerate(rows):
        bg = 'F8F8F7' if r_idx % 2 == 1 else 'FFFFFF'
        xml.append('<w:tr>')
        for idx, val in enumerate(row):
            align = "left" if idx == 0 and not val.replace('.','',1).isdigit() else "center"
            is_bold = "**" in val
            clean_val = val.replace("**", "")
            b_tag = '<w:b/>' if is_bold else ''
            xml.append(f"""  <w:tc>
    <w:tcPr>
      <w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>
      <w:shd w:val="clear" w:color="auto" w:fill="{bg}"/>
    </w:tcPr>
    <w:p>
      <w:pPr><w:spacing w:before="60" w:after="60"/><w:jc w:val="{align}"/></w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
          {b_tag}
          <w:sz w:val="21"/><w:sz-cs w:val="21"/>
        </w:rPr>
        <w:t xml:space="preserve">{escape(clean_val)}</w:t>
      </w:r>
    </w:p>
  </w:tc>""")
        xml.append('</w:tr>')

    xml.append('</w:tbl>')
    xml.append(p("", space_after=120))
    return "\n".join(xml)

def image_xml(rel_id, cx, cy, caption):
    return f"""<w:p>
  <w:pPr>
    <w:jc w:val="center"/>
    <w:spacing w:before="140" w:after="80"/>
  </w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:docPr id="1" name="Figure 1" descr="{escape(caption)}"/>
        <wp:cNvGraphicFramePr>
          <a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>
        </wp:cNvGraphicFramePr>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr>
                <pic:cNvPr id="0" name="Picture 1"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{rel_id}"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm>
                  <a:off x="0" y="0"/>
                  <a:ext cx="{cx}" cy="{cy}"/>
                </a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
<w:p>
  <w:pPr>
    <w:jc w:val="center"/>
    <w:spacing w:before="60" w:after="160"/>
  </w:pPr>
  <w:r>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:i/><w:sz w:val="21"/><w:sz-cs w:val="21"/><w:color w:val="555555"/>
    </w:rPr>
    <w:t xml:space="preserve">{escape(caption)}</w:t>
  </w:r>
</w:p>"""

doc_body = []

# ==============================================================================
# a) TITLE PAGE
# ==============================================================================
doc_body.append(p("", space_before=1200))
doc_body.append(p("INFORMATION RETRIEVAL LAB", bold=True, size=28, align="center", space_after=140, color="555555"))
doc_body.append(p("COURSE PROJECT REPORT", bold=True, size=24, align="center", space_after=600, color="777777"))

doc_body.append(p("ANIME SEARCH ENGINE", bold=True, size=46, align="center", space_after=200, color="111111"))
doc_body.append(p("A Positional Multi-Field Information Retrieval System with BM25F Ranking and Semantic Baselines", italic=True, size=26, align="center", space_after=1200, color="333333"))

doc_body.append(p("Submitted by:", bold=True, size=24, align="center", space_after=120))
doc_body.append(p("Arnold", bold=True, size=28, align="center", space_after=60))
doc_body.append(p("Roll Number: 29  |  Group: Topic A10", size=24, align="center", space_after=60))
doc_body.append(p("[Partner / Group Members: Roll Numbers]", italic=True, size=22, align="center", space_after=1200, color="666666"))

doc_body.append(p("Department of Computer Science and Engineering", size=24, align="center", space_after=80))
doc_body.append(p("Academic Year: 2025 – 2026", size=22, align="center", space_after=40, color="555555"))
doc_body.append(p("October 2026", size=22, align="center", space_after=0, color="555555"))

doc_body.append(page_break())

# ==============================================================================
# TABLE OF CONTENTS
# ==============================================================================
doc_body.append(h1("Table of Contents"))
toc_items = [
    ("1. Introduction", "2"),
    ("    1.1 Problem Statement", "2"),
    ("    1.2 Objectives of the Project", "2"),
    ("2. Methodology", "3"),
    ("    2.1 Text Preprocessing Pipeline", "3"),
    ("    2.2 From-Scratch Multi-Field Positional Inverted Index", "3"),
    ("    2.3 Query Parsing and Boolean Evaluation", "4"),
    ("    2.4 Ranking Models (TF-IDF, Okapi BM25, Fielded BM25F, LSA)", "4"),
    ("3. Tools and Software Used", "5"),
    ("4. Dataset Description", "5"),
    ("    4.1 Dataset Source and Curation", "5"),
    ("    4.2 Schema and Field Distributions", "5"),
    ("5. Implementation & Code Snapshots", "6"),
    ("    5.1 Preprocessing with Offset Preservation", "6"),
    ("    5.2 Inverted Index Construction & BM25F Scoring", "6"),
    ("    5.3 Two-Pointer Postings Intersection & Phrase Verification", "7"),
    ("    5.4 Web Application & Image Proxy Architecture", "7"),
    ("6. Results & Evaluation", "8"),
    ("    6.1 IR Core Correctness Testing", "8"),
    ("    6.2 Empirical Comparative Evaluation", "8"),
    ("    6.3 Preprocessing Ablation Study", "9"),
    ("    6.4 System Demonstration & UI Walkthrough", "9"),
    ("7. Conclusion & Future Improvements", "10"),
    ("    7.1 Summary of Contributions", "10"),
    ("    7.2 Engineering Trade-offs and Lessons Learned", "10"),
    ("    7.3 Potential Future Work", "10"),
    ("8. References", "11"),
]
for item, pg in toc_items:
    dots = ". " * (42 - len(item))
    doc_body.append(p(f"{item} {dots} {pg}", size=22, space_after=60, line=240))

doc_body.append(page_break())

# ==============================================================================
# b) INTRODUCTION
# ==============================================================================
doc_body.append(h1("1. Introduction"))

doc_body.append(h2("1.1 Problem Statement"))
doc_body.append(body_p("In large multimedia catalogs like anime repositories, discovering relevant titles is a multifaceted information retrieval challenge. Unlike general document search where users typically submit broad conceptual terms, anime search engine users exhibit highly divergent search behaviors:"))
doc_body.append(bullet_p("Known-Item Queries:", "Users search for a specific title (e.g., 'Death Note', 'One Piece', 'Cowboy Bebop') with the expectation that the exact title occupies the top rank immediately."))
doc_body.append(bullet_p("Thematic & Plot-Driven Queries:", "Users recall narrative premises without knowing titles, such as 'giant robots fighting an alien invasion', 'high school students falling in love', or 'detective solving impossible murders'."))
doc_body.append(bullet_p("Structured & Categorical Filtering:", "Users specify precise genre constraints or negative exclusions (e.g., 'genre:mecha', or 'zombies -genre:comedy')."))
doc_body.append(bullet_p("Exact Multi-Word Phrases:", "Users input contiguous concepts like '\"slice of life\"' or '\"time travel\"' where token proximity and exact word adjacency are required."))

doc_body.append(body_p("Traditional baseline retrieval systems—such as off-the-shelf TF-IDF vectorizers or naive keyword counters—fall short on this corpus because they concatenate all attributes into a single unstructured text string. When an anime title term appears incidentally in the lengthy synopsis of an unrelated series, the flat baseline often scores the unrelated document higher than the real series. In our initial experiments, a standard scikit-learn TF-IDF baseline achieved a known-item title retrieval Success@1 of only 18.0%. This demonstrated that treating document fields homogeneously severely degrades search precision."))

doc_body.append(h2("1.2 Objectives of the Project"))
doc_body.append(body_p("The primary objective of this project is to design, implement from scratch, and empirically validate a domain-specific Information Retrieval system tailored for anime discovery. Specifically, our objectives encompass:"))
doc_body.append(bullet_p("From-Scratch IR Architecture:", "Build a custom, high-throughput positional multi-field inverted index without relying on external search engines or proprietary indexers (such as Lucene or Elasticsearch)."))
doc_body.append(bullet_p("Multi-Field Scoring (BM25F):", "Implement Okapi BM25 and Fielded BM25 (BM25F) to appropriately weight distinct document fields—assigning title matches a 3x weight, genre matches a 2x weight, and synopsis matches a 1x weight, while accounting for non-linear term saturation and field-specific length normalization."))
doc_body.append(bullet_p("Expressive Query Language:", "Construct an Abstract Syntax Tree (AST) query parser supporting ranked free text, exact contiguous phrase queries (via positional posting verification), boolean operators (AND, OR, NOT), field-scoped filters (genre:, title:), and term exclusions (-term)."))
doc_body.append(bullet_p("Configurable Preprocessing & Ablation:", "Develop an extensible text analysis pipeline (normalization, stopword filtering with position preservation, Porter stemming, and bigrams) and evaluate the marginal contribution of each component."))
doc_body.append(bullet_p("Baseline Comparison & Semantic Retrieval:", "Integrate standard Scikit-learn TF-IDF and Latent Semantic Analysis (TruncatedSVD) as formal benchmark baselines."))
doc_body.append(bullet_p("Interactive Web Interface:", "Provide an ergonomic Flask-based web application with dynamic relevance bars, responsive poster rendering via the Kitsu API, persistent caching, and customizable document display limits."))

doc_body.append(page_break())

# ==============================================================================
# c) METHODOLOGY
# ==============================================================================
doc_body.append(h1("2. Methodology"))

doc_body.append(h2("2.1 Text Preprocessing Pipeline"))
doc_body.append(body_p("Text preprocessing is the foundational phase of our retrieval architecture. It transforms raw, irregular strings into standardized token sequences. Our preprocessing pipeline (implemented in preprocess.py) executes five sequential transformations:"))
doc_body.append(bullet_p("Unicode & Accent Normalization:", "All characters are decomposed into standard ASCII equivalents using NFKD normalization (e.g., converting accented characters like 'é' to 'e'). Curly typographical apostrophes ('\u2019' and '\u2018') are standardized to straight single quotes."))
doc_body.append(bullet_p("Punctuation & HTML Stripping:", "HTML entities and markup tags (common in scraped synopses) are removed via regular expression substitution. Possessive markers ('s) are stripped cleanly without separating the root word (e.g., 'journey\'s' becomes 'journey'). Contractions are flattened ('don\'t' becomes 'dont')."))
doc_body.append(bullet_p("Tokenization:", "Text is partitioned into alphanumeric tokens using the regular expression [a-z0-9]+, discarding meaningless symbols."))
doc_body.append(bullet_p("Position-Preserving Stopword Removal:", "Standard English stopwords (318 terms from scikit-learn's stopword collection) are eliminated from the vocabulary. Crucially, our tokenizer records the raw stream position index of every token. When a stopword is dropped, its positional slot is preserved. This architectural decision enables phrase queries like '\"time of eve\"' to demand genuine positional offsets despite 'of' being omitted from the inverted index."))
doc_body.append(bullet_p("Porter Stemming with Memoization:", "Tokens are reduced to their morphological stems using the Porter Stemming algorithm. Because repeated stemming of frequent terms is computationally expensive, we wrap the stemmer in an in-memory dictionary cache, reducing preprocessing time across the 5,000 document corpus to under 1.5 seconds."))

doc_body.append(h2("2.2 From-Scratch Multi-Field Positional Inverted Index"))
doc_body.append(body_p("Instead of maintaining a flat word list, our index (inverted_index.py) partitions terms across three independent document fields: title, genre, and synopsis. The central data structure is mapped as:"))
doc_body.append(p("Index[field][term]  -->  PostingList(doc_ids, tfs, positions)", italic=True, size=23, align="center", space_after=100))
doc_body.append(body_p("For each posting, doc_ids and tfs are stored as sorted arrays. The positions array contains a sub-list of exact token indices where the term occurred in that field for that document. By maintaining sorted document identifiers, set operations (intersection, union, difference) are executed in linear O(N + M) time using two-pointer merge algorithms rather than expensive Python hash-set conversions."))

doc_body.append(h2("2.3 Query Parsing and Boolean Evaluation"))
doc_body.append(body_p("Our query parser (query_parser.py) converts raw search inputs into a structured Abstract Syntax Tree (AST). The query engine recognizes two operational modes:"))
doc_body.append(bullet_p("Ranked Retrieval Mode:", "Triggered when no uppercase boolean operators are present. Any field filters (e.g., genre:mecha) and phrase constraints are treated as hard filters, while plain words are treated as soft scoring terms."))
doc_body.append(bullet_p("Boolean Retrieval Mode:", "Triggered when uppercase operators (AND, OR, NOT) are detected. The expression is parsed into nested logical nodes with precedence handling and parentheses grouping. Candidate document sets are retrieved by evaluating the AST over the inverted index postings."))

doc_body.append(h2("2.4 Ranking Models & Mathematical Formulations"))
doc_body.append(body_p("Once candidate documents are isolated, four ranking models are available for comparative scoring:"))

doc_body.append(h3("1. Log-TF-IDF (Own Inverted Index)"))
doc_body.append(body_p("Scored term-at-a-time by traversing only the posting lists of the query terms. The term frequency is log-dampened, multiplied by smoothed inverse document frequency, and normalized by the cosine norm of the document vector:"))
doc_body.append(p("Score(d, q) = Sum_{t in q} [ (1 + ln(tf_{d,t})) * ln(1 + N / df_t) ] / ||d||", italic=True, size=22, align="center", space_after=80))

doc_body.append(h3("2. Okapi BM25"))
doc_body.append(body_p("Classic BM25 treats the concatenated document fields as a single text with term saturation parameter k1 = 1.2 and document length normalization b = 0.75:"))
doc_body.append(p("Score_BM25(d, q) = Sum_{t in q} IDF(t) * [ tf_{d,t} * (k1 + 1) ] / [ tf_{d,t} + k1 * (1 - b + b * (L_d / avgL)) ]", italic=True, size=22, align="center", space_after=80))

doc_body.append(h3("3. Fielded BM25 (BM25F) - Our Proposed Core Model"))
doc_body.append(body_p("BM25F decomposes the document into distinct streams. First, it computes an effective term frequency (tf_tilde) by taking a weighted sum of length-normalized frequencies across all fields f in {title, genre, synopsis}:"))
doc_body.append(p("tf_tilde_{d,t} = Sum_{f} w_f * [ tf_{f,d,t} / (1 - b_f + b_f * (L_{f,d} / avgL_f)) ]", italic=True, size=22, align="center", space_after=80))
doc_body.append(body_p("Where field weights and length normalization penalties were tuned to:"))
doc_body.append(bullet_p("Title Field:", "Weight w_title = 3.0, Length penalty b_title = 0.3 (titles are short; length variation should not heavily penalize them)."))
doc_body.append(bullet_p("Genre Field:", "Weight w_genre = 2.0, Length penalty b_genre = 0.2."))
doc_body.append(bullet_p("Synopsis Field:", "Weight w_synopsis = 1.0, Length penalty b_synopsis = 0.75 (long synopses are heavily normalized)."))
doc_body.append(body_p("The final BM25F document score is calculated by applying non-linear saturation to the effective term frequency:"))
doc_body.append(p("Score_BM25F(d, q) = Sum_{t in q} IDF(t) * [ tf_tilde_{d,t} / (k1 + tf_tilde_{d,t}) ]", italic=True, size=22, align="center", space_after=80))

doc_body.append(h3("4. Latent Semantic Analysis (LSA Baseline)"))
doc_body.append(body_p("As a semantic baseline, we construct a 150-dimensional dense concept space using Truncated SVD over the sklearn TF-IDF matrix. Cosine similarity between the projected query vector and document embeddings captures conceptual overlap, useful for paraphrase-heavy narrative queries."))

doc_body.append(page_break())

# ==============================================================================
# d) TOOLS & SOFTWARE USED & e) DATASET DESCRIPTION
# ==============================================================================
doc_body.append(h1("3. Tools and Software Used"))
doc_body.append(body_p("The project was engineered using modern open-source Python technologies, selected for performance, maintainability, and clean separation of concerns:"))

tools_headers = ["Component / Tool", "Version", "Role in Project Architecture"]
tools_rows = [
    ["Python", "3.14 / 3.x", "Core runtime environment for all indexing, parsing, and ranking algorithms."],
    ["Flask", "3.1.3", "Lightweight WSGI web server handling search routing, templates, and REST image proxies."],
    ["NumPy & Pandas", "2.5.3 / 3.0.5", "High-performance tabular data manipulation, matrix dot-products, and evaluation analysis."],
    ["NLTK", "3.10.3", "Porter Stemmer implementation used in the morphological preprocessing pipeline."],
    ["Scikit-Learn", "1.9.1", "Baseline TfidfVectorizer, TruncatedSVD for LSA semantic modeling, and stopword corpus."],
    ["Requests", "2.34.2", "Asynchronous HTTP client querying the external Kitsu Anime API for live posters."],
    ["HTML5 / CSS3 / JS", "Modern ES6", "Responsive user interface featuring dark/light theme toggle, score bars, and limit filters."]
]
doc_body.append(table_xml(tools_headers, tools_rows, [2200, 1600, 5560]))

doc_body.append(h1("4. Dataset Description"))

doc_body.append(h2("4.1 Dataset Source and Curation"))
doc_body.append(body_p("Our corpus consists of 5,000 anime titles curated from MyAnimeList (MAL), the largest global anime database. The raw dataset was pre-filtered to include the most popular and highly rated television shows, movies, and OVAs, ensuring realistic document diversity across release years from 1970 to 2026."))

doc_body.append(h2("4.2 Schema and Field Distributions"))
doc_body.append(body_p("The dataset is stored in a clean CSV file (anime_clean.csv, 2.8 MB). Each record contains five primary attributes:"))

schema_headers = ["Column Name", "Data Type", "Description & Statistical Role"]
schema_rows = [
    ["animeID", "Integer", "Unique identifier corresponding to the canonical MyAnimeList anime record."],
    ["name", "String", "Official English or Romaji title of the anime series or film (Indexed in Title field)."],
    ["score", "Float (1.0 - 10.0)", "Community weighted average rating on MAL (Used as secondary tie-breaking criterion)."],
    ["genre", "String (CSV)", "Comma-delimited genre and demographic tags, e.g., Action, Sci-Fi, Mecha (Indexed in Genre field)."],
    ["synopsis", "Text", "Unabridged narrative plot summary, ranging from 20 to 350 words (Indexed in Synopsis field)."]
]
doc_body.append(table_xml(schema_headers, schema_rows, [2000, 1800, 5560]))

doc_body.append(body_p("Across the 5,000 documents, the average field lengths before stopword filtering are: Title: 3.4 tokens; Genre: 3.8 tokens; Synopsis: 82.6 tokens. This substantial disparity underscores why length normalization (via the b parameter in BM25F) is essential to prevent long synopsis descriptions from overshadowing concise title tokens."))

doc_body.append(page_break())

# ==============================================================================
# f) IMPLEMENTATION & CODE SNAPSHOTS
# ==============================================================================
doc_body.append(h1("5. Implementation & Code Snapshots"))
doc_body.append(body_p("This section highlights the critical functions powering our Information Retrieval core."))

doc_body.append(h2("5.1 Preprocessing Pipeline with Offset Preservation"))
doc_body.append(body_p("The Preprocessor class (preprocess.py) extracts normalized (term, position) tuples. By preserving token offsets when stopwords are encountered, downstream phrase queries can strictly verify token distance:"))

code_prep = """class Preprocessor:
    def analyze(self, text, with_bigrams=None):
        clean = self.normalize(text)
        tokens = _TOKEN_RE.findall(clean)
        out = []
        for pos, raw in enumerate(tokens):
            if self.stopwords and raw in ENGLISH_STOP_WORDS:
                continue  # stopword slot preserved via raw position index!
            term = self._stem_word(raw) if self.stem else raw
            out.append((term, pos))
        return out"""
doc_body.append(code_box(code_prep))

doc_body.append(h2("5.2 Multi-Field BM25F Scoring Implementation"))
doc_body.append(body_p("In inverted_index.py, score_term calculates length-normalized effective frequencies across all fields for a given query term, applying BM25F non-linear saturation:"))

code_bm25f = """def score_term(self, term, field=None, model="bm25f", qtf=1):
    # Retrieve precomputed posting lists for the term
    # Accumulate length-normalized effective term frequency across fields:
    scores = {}
    for f in (self.fields if field is None else [field]):
        pl = self.index[f].get(term)
        if not pl: continue
        w, b, avg_l = self.weights[f], self.b[f], self.avg_len[f]
        for d, tf in zip(pl.doc_ids, pl.tfs):
            norm_tf = tf / (1.0 - b + b * (self.doc_lens[f][d] / avg_l))
            eff_tf[d] = eff_tf.get(d, 0.0) + w * norm_tf

    # Apply BM25F non-linear saturation:
    idf = self.idf(term)
    for d, tf_tilde in eff_tf.items():
        scores[d] = idf * (tf_tilde / (self.k1 + tf_tilde)) * qtf
    return scores"""
doc_body.append(code_box(code_bm25f))

doc_body.append(h2("5.3 Two-Pointer Postings Intersection"))
doc_body.append(body_p("Two-pointer merge algorithm (inverted_index.py) merges sorted posting lists in linear time O(N + M):"))

code_merge = """def intersect(p1, p2):
    i, j, out = 0, 0, []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            out.append(p1[i]); i += 1; j += 1
        elif p1[i] < p2[j]:
            i += 1
        else:
            j += 1
    return out"""
doc_body.append(code_box(code_merge))

doc_body.append(h2("5.4 Persistent Poster Caching & Result Limit Handling"))
doc_body.append(body_p("In app.py, posters fetched from Kitsu are persisted to disk (poster_cache.json) to eliminate duplicate network requests. Additionally, flexible limit parameters allow users to view 10, 25, 50, 100, or all matching documents:"))

code_app = """@app.route("/", methods=["GET"])
def home():
    query = request.args.get("q", "").strip()
    model = request.args.get("model", "bm25f")
    limit_str = request.args.get("limit", "10").strip().lower()
    top_k = None if limit_str == "all" else int(limit_str)
    
    if request.args.get("browse") == "1" or query == "*":
        results, info = get_all_documents(top_k=top_k)
    elif query:
        results, info = run_search(query, model, top_k=top_k)
    return render_template("index.html", query=query, results=results, info=info, ...)"""
doc_body.append(code_box(code_app))

doc_body.append(page_break())

# ==============================================================================
# g) RESULTS & EVALUATION
# ==============================================================================
doc_body.append(h1("6. Results & Evaluation"))

doc_body.append(h2("6.1 IR Core Correctness Testing"))
doc_body.append(body_p("Before benchmark evaluation, we executed test_ir.py containing 30 automated correctness unit checks. The test suite compares every inverted index retrieval output against a brute-force scan of the raw 5,000 records. All 30 checks passed, verifying:"))
doc_body.append(bullet_p("Merge Algorithms:", "Two-pointer intersect, union, and difference match Python set operations across 200 randomized trials."))
doc_body.append(bullet_p("Positional Verification:", "Multi-word phrases ('time travel', 'giant robot', 'slice of life') strictly demand contiguous token offsets."))
doc_body.append(bullet_p("Field Isolation:", "title:naruto matches only titles; genre:mecha strictly enforces genre classification."))

doc_body.append(h2("6.2 Empirical Comparative Evaluation"))
doc_body.append(body_p("We evaluated five retrieval models across two standardized benchmark tasks (evaluate.py):"))
doc_body.append(bullet_p("Test A (Topical Search):", "10 complex natural language theme queries (e.g., 'giant robots fighting alien invasion', 'high school romance'). Relevance was evaluated using target genre overlap proxy across Precision@5 (P@5), Precision@10 (P@10), and Average Precision (AP@10)."))
doc_body.append(bullet_p("Test B (Known-Item Search):", "300 titles randomly sampled from the catalog used as search queries. Relevance was defined as retrieving the exact matching document. Evaluated via Mean Reciprocal Rank (MRR@10) and Success@1 (hit at rank 1)."))

eval_headers = ["Retrieval Model", "P@5", "P@10", "AP@10", "Title MRR@10", "Title Success@1"]
eval_rows = [
    ["TF-IDF (sklearn, flat baseline)", "0.660", "0.690", "0.553", "0.258", "0.180"],
    ["LSA (sklearn, 150 concepts)", "0.760", "0.710", "0.620", "0.107", "0.057"],
    ["TF-IDF (from-scratch index)", "0.680", "0.740", "0.610", "0.737", "0.643"],
    ["Okapi BM25 (from-scratch index)", "0.760", "0.750", "0.622", "0.798", "0.720"],
    ["**BM25F (Proposed Core Model)**", "**0.780**", "**0.810**", "**0.662**", "**0.906**", "**0.873**"]
]
doc_body.append(table_xml(eval_headers, eval_rows, [2760, 1300, 1300, 1300, 1400, 1300]))

doc_body.append(body_p("Analysis of Results:"))
doc_body.append(bullet_p("BM25F Dominance:", "Fielded BM25 achieved top performance across all metrics. On known-item title search, BM25F reached an impressive 0.906 MRR@10 and 87.3% Success@1—nearly a 5x improvement over the flat sklearn TF-IDF baseline (18.0%). This confirms that assigning a 3x weight to the title field prevents false matches in lengthy synopses."))
doc_body.append(bullet_p("LSA Trade-off:", "Latent Semantic Analysis performed well on broad conceptual queries (robots AP: 0.73, pirates AP: 0.79) but collapsed on known-item searches (5.7% Success@1), reflecting the inherent trade-off of dense concept projections losing exact lexical tokens."))

doc_body.append(h2("6.3 Preprocessing Ablation Study"))
doc_body.append(body_p("To quantify the marginal value of each preprocessing stage, we executed ablation.py, holding the corpus and BM25F ranking constant:"))

abl_headers = ["Pipeline Configuration", "Vocabulary", "Postings", "Index Build Time", "P@10", "AP@10", "Title MRR@10"]
abl_rows = [
    ["Raw (No stem, no stop)", "28,349", "339,246", "1.20 s", "0.680", "0.550", "0.908"],
    ["Stopwords only", "28,051", "229,837", "0.96 s", "0.690", "0.561", "0.908"],
    ["Stemming only", "21,558", "334,222", "1.62 s", "0.800", "0.668", "0.905"],
    ["**Stem + Stop (Production)**", "**21,349**", "**225,498**", "**1.40 s**", "**0.810**", "**0.662**", "**0.906**"],
    ["Stem + Stop + Bigrams", "100,969", "349,936", "2.61 s", "0.820", "0.674", "0.910"]
]
doc_body.append(table_xml(abl_headers, abl_rows, [2260, 1150, 1150, 1200, 1100, 1150, 1350]))

doc_body.append(body_p("Stemming provided the single largest gain (+0.118 AP@10) by conflating morphological variants like 'robot/robots'. Adding stopword filtering reduced posting list memory consumption by 32.5% (from 334k to 225k postings) while slightly boosting P@10."))

doc_body.append(h2("6.4 System Demonstration & UI Walkthrough"))
doc_body.append(body_p("The web application presents a modern, responsive card-based interface. In Figure 1, the user searches for 'giant robots fighting an alien invasion'. The system executes BM25F fielded retrieval in 3.9 milliseconds across 5,000 documents, retrieving 579 matching records."))

# Embedded screenshot!
img_path = "screenshot_ui.png"
if os.path.exists(img_path):
    # 5.6 inches width: 5.6 * 914400 = 5120640 EMUs. Height = 5120640 / 1.563 = 3276161 EMUs
    doc_body.append(image_xml("rIdImg1", 5120640, 3276161, "Figure 1: Anime Search Engine Web Interface displaying BM25F fielded ranked retrieval with dynamic score bars, filter pills, and poster cards."))

doc_body.append(page_break())

# ==============================================================================
# h) CONCLUSION & i) REFERENCES
# ==============================================================================
doc_body.append(h1("7. Conclusion & Future Improvements"))

doc_body.append(h2("7.1 Summary of Contributions"))
doc_body.append(body_p("This project successfully demonstrated the complete lifecycle of a specialized Information Retrieval engine. Key achievements include:"))
doc_body.append(bullet_p("From-Scratch Engineering:", "Implemented a fully functioning positional multi-field inverted index and boolean query parser with zero reliance on third-party search libraries."))
doc_body.append(bullet_p("Fielded BM25F Superiority:", "Proved experimentally that assigning weighted importance to document fields (title 3x, genre 2x, synopsis 1x) with length normalization solves the title dilution problem, raising known-item Success@1 from 18.0% to 87.3%."))
doc_body.append(bullet_p("Complete Production Stack:", "Delivered a responsive web interface with live Kitsu poster resolution, persistent disk caching, and full catalog browsing capabilities."))

doc_body.append(h2("7.2 Engineering Trade-offs & Lessons Learned"))
doc_body.append(body_p("A key insight from our implementation was the critical importance of position preservation during stopword filtering. Naive stopword removal destroys adjacency metadata, corrupting phrase searches. In contrast, preserving positional offsets maintains phrase integrity without indexing common words. Furthermore, our ablation study verified that stemming is the most impactful preprocessing step for narrative queries, while field weighting is the most impactful step for title searches."))

doc_body.append(h2("7.3 Potential Future Improvements"))
doc_body.append(bullet_p("Hybrid Dense-Sparse Retrieval:", "Integrate a compact transformer bi-encoder (e.g., all-MiniLM-L6-v2) alongside BM25F using Reciprocal Rank Fusion (RRF) to merge exact lexical matching with deep semantic understanding."))
doc_body.append(bullet_p("Fuzzy Matching & Typo Tolerance:", "Incorporate Levenshtein distance automatas or trie-based symmetric delete algorithms to tolerate misspellings in anime titles."))
doc_body.append(bullet_p("Implicit Feedback & Learning to Rank:", "Record user click-through interactions and train a lightweight LambdaMART or logistic regression re-ranker."))

doc_body.append(h1("8. References"))
refs = [
    "[1] C. D. Manning, P. Raghavan, and H. Schütze, Introduction to Information Retrieval. Cambridge University Press, 2008.",
    "[2] S. Robertson and H. Zaragoza, 'The Probabilistic Relevance Framework: BM25 and Beyond,' Foundations and Trends in Information Retrieval, vol. 3, no. 4, pp. 333–389, 2009.",
    "[3] H. Zaragoza, N. Craswell, M. Taylor, S. Svore, and K. Lykke, 'Microsoft Cambridge at TREC-13: Web and Hard Tracks,' in NIST Special Publication, 2004.",
    "[4] S. Deerwester, S. T. Dumais, G. W. Furnas, T. K. Landauer, and R. Harshman, 'Indexing by Latent Semantic Analysis,' Journal of the American Society for Information Science, vol. 41, no. 6, pp. 391–407, 1990.",
    "[5] M. F. Porter, 'An algorithm for suffix stripping,' Program: Electronic Library and Information Systems, vol. 14, no. 3, pp. 130–137, 1980.",
    "[6] MyAnimeList API & Kitsu Open Anime API Documentation (https://kitsu.docs.apiary.io/)."
]
for r in refs:
    doc_body.append(p(r, size=21, space_after=80, line=240))

# Build document XML
doc_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
  <w:body>
    {''.join(doc_body)}
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>"""

# Relationships
doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rIdImg1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>
</Relationships>"""

output_filename = "Anime_Search_Engine_Project_Report.docx"

# Package into docx
from create_report import build_docx
build_docx(output_filename, doc_xml, doc_rels, image_path="screenshot_ui.png")
print(f"Report generated successfully: {output_filename} ({os.path.getsize(output_filename)} bytes)")


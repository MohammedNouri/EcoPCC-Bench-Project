# Compilation de l'article (nécessite texlive-lang-french ; sinon : xelatex + polyglossia)
article_ecopcc.pdf: article_ecopcc.tex
	pdflatex -interaction=nonstopmode article_ecopcc.tex
	pdflatex -interaction=nonstopmode article_ecopcc.tex
clean:
	rm -f *.aux *.log *.out *.toc

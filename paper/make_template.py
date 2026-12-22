import re
s=open('main.tex').read()
def fl(e,l):
    q=re.escape(e);return next(b for b in re.findall(r'\\begin\{'+q+r'\}.*?\\end\{'+q+r'\}',s,re.S) if l in b)
pre=s[:s.index('\\begin{abstract}')];refs=s[s.index('\\bibliographystyle'):] if '\\bibliographystyle' in s else s[s.index('\\begin{thebibliography}'):]
w=lambda t:'\\textbf{[WRITE: '+t+']}\n\n'
o=pre+'\\begin{abstract}\n'+w('abstract, last. Problem, what we tested, main result with CI, what it means.')+'\\end{abstract}\n\\begin{IEEEkeywords}\nalarm fatigue, dataset shift, external validation, intensive care monitoring, risk control, ventricular tachycardia\n\\end{IEEEkeywords}\n\n'
o+='\\section{Introduction}\n'+w('about half a page. Cite \\cite{drew2014,clifford2016,clifford2015,plesinger2016,lehman2023,syed2026,papastathopoulos2026,wu2026,bates2021}')
o+='\\section{Methods}\n'+''.join('\\subsection{%s}\n'%a+w(b) for a,b in (('Data','\\cite{vtacdata,pollard2026,saeed2011,aboukhalil2008}'),('Certification','\\cite{clopper1934,bates2021}')))
o+=fl('table','tab:spec')+'\n\n'+''.join('\\subsection{%s}\n'%a+w(b) for a,b in (('Filters','cite Table~\\ref{tab:spec} and \\cite{pedregosa2011,zong2003,wang2017,fawaz2020}'),('Rule-based comparator','\\cite{plesinger2016}'),('Registration and endpoints','both OSF links, the repository, Holm \\cite{holm1979}')))
t=fl('table','tab:sub');assert '1,000 random draws' in t
o+='\\section{Results}\n'+fl('table*','tab:main')+'\n\n'+fl('figure','fig1.pdf')+'\n\n'+fl('figure','fig2.pdf')+'\n\n'+t.replace('1,000 random draws','3,000 random draws')+'\n\n'+w('study 1, then the primary result of study 2, then the comparison, then post hoc findings. Use Table~\\ref{tab:main}, Table~\\ref{tab:sub}, Figs.~\\ref{fig:forest} and \\ref{fig:curve}')
o+='\\section{Discussion}\n'+w('your view of what this means, then the limitations')+'\\section{Conclusion}\n'+w('two or three sentences')+'\\clearpage\n\\section*{Acknowledgment}\n'+w('thanks to the dataset creators; an AI disclosure that is true at submission')+refs
open('draft.tex','w').write(o)

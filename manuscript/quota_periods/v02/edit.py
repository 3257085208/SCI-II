from pathlib import Path
s=Path('../paper.tex').read_text().replace('Research draft','Draft v0.2')
s=s.replace('Full-cohort application estimates remain exploratory pending reconstruction of the measurement windows.',r'Using the scheduled counts and reported threshold fractions, we bound the mean increase in requests above 35 ms at 37.64 to 68.58 percentage points across 40 burst blocks, conditional on complete recording. No request crossed that threshold in 20 Poisson blocks at the same target rate. The full-cohort p99 estimates remain exploratory.')
s=s.replace(r'\section{Experimental design}',r'\input{related}'+'\n'+r'\section{Experimental design}').replace(r'\section{Closed workloads',r'\input{intervals}'+'\n'+r'\section{Closed workloads')
s=s.replace('Establishing its magnitude requires the same measurement window across all trials.', 'Threshold counts constrain the size of the burst penalty even under extreme assignments of warm-up requests. Estimating the corresponding p99 effect still requires aligned request windows.')
s=s.replace(r'\end{thebibliography}',r'''\bibitem{source} Linux kernel contributors. Linux v6.18, kernel/sched/fair.c, function \texttt{init\_cfs\_bandwidth}. \url{https://github.com/torvalds/linux/blob/v6.18/kernel/sched/fair.c#L6543-L6548}
\bibitem{ugedal} O. Ugedal and R. Kumar. Mitigating Unnecessary Throttling in Linux CFS Bandwidth Control. IEEE SBAC-PAD, 2022. \url{https://doi.org/10.1109/SBAC-PAD55451.2022.00044}
\bibitem{tail} J. Dean and L. A. Barroso. The Tail at Scale. Communications of the ACM, 56(2), 74--80, 2013. \url{https://doi.org/10.1145/2408776.2408794}
\end{thebibliography}''')
Path('paper.tex').write_text(s)

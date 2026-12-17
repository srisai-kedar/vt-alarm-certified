function [pks,locs]=findpeaks(x)
% MATLAB-default findpeaks (no options): every local maximum, i.e. a sample greater than
% its left neighbour and not followed by a larger value; for a flat top, the first sample
% of the plateau, if the plateau then drops. End points are never peaks. Shim replacing
% Octave's signal-package findpeaks, whose defaults (MinPeakHeight = 2*SD) differ.
isrow_in = isrow(x); x = x(:); N = numel(x); locs = [];
i = 2;
while i <= N-1
  if x(i) > x(i-1)
    j = i;
    while j < N && x(j+1) == x(i)
      j = j + 1;
    end
    if j < N && x(j+1) < x(i)
      locs(end+1,1) = i;
    end
    i = j + 1;
  else
    i = i + 1;
  end
end
pks = x(locs);
if isrow_in, pks = pks.'; locs = locs.'; end
end

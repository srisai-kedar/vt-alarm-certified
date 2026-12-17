function [tm,signal,Fs,siginfo]=rdmat(recordName)
% Data reader replacing the WFDB2MAT reader of the original entry (the only file changed).
% Loads <recordName>.mat written by brule_export.py: signal (N x C, physical units), names.
S = load([recordName '.mat']);
signal = double(S.signal);
Fs = 250;
tm = ((1:size(signal,1))'-1)/Fs;
names = cellstr(S.names);
for c=1:numel(names)
  siginfo(c).Units = '';
  siginfo(c).Baseline = 0;
  siginfo(c).Gain = 1;
  siginfo(c).Description = strtrim(names{c});
end
end

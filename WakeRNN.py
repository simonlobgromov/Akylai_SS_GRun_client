import torch

class WakeRNN(torch.nn.Module):
    
    def __init__(self, input: int = 46080, n_hiddens: int = 100, num_layers: int = 1, dropout: float = 0):
        super(WakeRNN, self).__init__()
        self.n_hidden = n_hiddens
        self.n_layers = num_layers
        self.lstm = torch.nn.LSTM(input_size=input,
                                  num_layers=num_layers,
                                  hidden_size=n_hiddens, 
                                  dropout=dropout, 
                                  batch_first=True)
        
        self.linear = torch.nn.Linear(in_features=n_hiddens, out_features=2)
        self.drop = torch.nn.Dropout(p=dropout)
        
    def forward(self, x, hidden): 
        out, hidden = self.lstm(x, hidden)
        out = self.drop(out)
        out = out.contiguous().view(-1, self.n_hidden)
        out = self.linear(out)
        return out, hidden
    
    def init_hidden(self, batch_size): 
        weight = next(self.parameters()).data
        return (weight.new(self.n_layers, batch_size, self.n_hidden).zero_(), 
                 weight.new(self.n_layers,  batch_size, self.n_hidden).zero_())
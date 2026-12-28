int soma(Iterable<int> valores) => valores.fold(0, (total, item) => total + item);

// 230013_aarin.cpp
// Aarin Sheth | CS253 Assignment 1
// Compile: g++ -std=c++17 -O2 -o analyzer 230013_aarin.cpp

#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <memory>
#include <chrono>
#include <cctype>
#include <stdexcept>
#include <iomanip>

using namespace std;

// Fixed size buffer - using raw array so it can't resize like vector would
template <typename T>
class FixedBuffer
{
public:
    FixedBuffer(size_t sz) : size(sz), buf(new T[sz])
    {
        if (sz == 0)
            throw invalid_argument("Buffer size can't be zero");
    }
    ~FixedBuffer() { delete[] buf; }
    FixedBuffer(const FixedBuffer &) = delete;
    FixedBuffer &operator=(const FixedBuffer &) = delete;

    T *get() { return buf; }
    size_t getSize() { return size; }

private:
    size_t size;
    T *buf;
};

// Reads file in fixed chunks, handles words split across boundaries
class BufferedFileReader
{
public:
    BufferedFileReader(const string &path, size_t bufBytes) : buffer(bufBytes)
    {
        file.open(path, ios::binary);
        if (!file.is_open())
            throw runtime_error("Cannot open file: " + path);
    }

    bool readChunk(string &out)
    {
        if (done && leftover.empty())
            return false;

        out.clear();
        if (!leftover.empty())
            out.swap(leftover);
        if (done)
            return !out.empty();

        file.read(buffer.get(), buffer.getSize());
        streamsize n = file.gcount();

        if (n <= 0)
        {
            done = true;
            return !out.empty();
        }

        out.append(buffer.get(), n);
        if (file.eof())
        {
            done = true;
            return true;
        }

        // find last non-alphanumeric char, save everything after it for next call
        size_t pos = out.size();
        while (pos > 0 && isalnum((unsigned char)out[pos - 1]))
            pos--;

        if (pos < out.size())
        {
            leftover = out.substr(pos);
            out.resize(pos);
        }
        else
        {
            leftover.swap(out);
            out.clear();
        }

        if (!out.empty())
            return true;
        return readChunk(out); // whole buffer was mid-word, read more
    }

private:
    FixedBuffer<char> buffer;
    ifstream file;
    string leftover;
    bool done = false;
};

// Tokenizer - two overloads to satisfy overloading requirement
class Tokenizer
{
public:
    // overload 1: default min length
    template <typename Callback>
    void tokenize(const string &data, Callback cb) const
    {
        tokenize(data, 1, cb);
    }

    // overload 2: custom min length
    template <typename Callback>
    void tokenize(const string &data, size_t minLen, Callback cb) const
    {
        string word;
        for (size_t i = 0; i <= data.size(); i++)
        {
            char ch = (i < data.size()) ? data[i] : '\0';
            if (i < data.size() && isalnum((unsigned char)ch))
            {
                word += (char)tolower((unsigned char)ch);
            }
            else
            {
                if (word.size() >= minLen)
                    cb(word);
                word.clear();
            }
        }
    }
};

// Stores one frequency map per version
class VersionedIndex
{
public:
    using FreqMap = unordered_map<string, size_t>;

    void build(const string &version, BufferedFileReader &reader, const Tokenizer &tok)
    {
        if (data.count(version))
            throw runtime_error("Version already exists: " + version);

        FreqMap &fm = data[version];
        string chunk;
        while (reader.readChunk(chunk))
        {
            tok.tokenize(chunk, 1UL, [&fm](const string &w)
                         { fm[w]++; });
        }
    }

    size_t freq(const string &version, const string &word) const
    {
        auto it = data.find(version);
        if (it == data.end())
            throw runtime_error("Unknown version: " + version);
        auto wt = it->second.find(word);
        return wt != it->second.end() ? wt->second : 0;
    }

    const FreqMap &getMap(const string &version) const
    {
        auto it = data.find(version);
        if (it == data.end())
            throw runtime_error("Unknown version: " + version);
        return it->second;
    }

private:
    unordered_map<string, FreqMap> data;
};

// Abstract query base class
class Query
{
public:
    virtual void execute(const VersionedIndex &idx) const = 0;
    virtual string desc() const = 0;
    virtual ~Query() {}
};

class WordQuery : public Query
{
public:
    WordQuery(const string &v, const string &w) : ver(v), word(w) {}

    void execute(const VersionedIndex &idx) const override
    {
        cout << "  Version   : " << ver << "\n"
             << "  Word      : " << word << "\n"
             << "  Frequency : " << idx.freq(ver, word) << "\n";
    }

    string desc() const override
    {
        return "word [version=" + ver + ", word=" + word + "]";
    }

private:
    string ver, word;
};

class DiffQuery : public Query
{
public:
    DiffQuery(const string &a, const string &b, const string &w)
        : v1(a), v2(b), word(w) {}

    void execute(const VersionedIndex &idx) const override
    {
        size_t f1 = idx.freq(v1, word);
        size_t f2 = idx.freq(v2, word);
        long delta = (long)f2 - (long)f1;

        cout << "  Version1  : " << v1 << " (freq = " << f1 << ")\n"
             << "  Version2  : " << v2 << " (freq = " << f2 << ")\n"
             << "  Word      : " << word << "\n"
             << "  Difference: " << (delta >= 0 ? "+" : "") << delta
             << " (" << v2 << " - " << v1 << ")\n";
    }

    string desc() const override
    {
        return "diff [v1=" + v1 + ", v2=" + v2 + ", word=" + word + "]";
    }

private:
    string v1, v2, word;
};

class TopKQuery : public Query
{
public:
    TopKQuery(const string &v, size_t topk) : ver(v), k(topk) {}

    void execute(const VersionedIndex &idx) const override
    {
        const VersionedIndex::FreqMap &fm = idx.getMap(ver);

        vector<pair<string, size_t>> words(fm.begin(), fm.end());
        sort(words.begin(), words.end(), [](const pair<string, size_t> &a, const pair<string, size_t> &b)
             { return a.second != b.second ? a.second > b.second : a.first < b.first; });

        size_t lim = min(k, words.size());
        cout << "  Version   : " << ver << "\n"
             << "  Top-K     : " << k << "\n";
        for (size_t i = 0; i < lim; i++)
        {
            cout << "    " << setw(4) << right << (i + 1)
                 << ". " << setw(28) << left << words[i].first
                 << " " << words[i].second << "\n";
        }
    }

    string desc() const override
    {
        return "top [version=" + ver + ", k=" + to_string(k) + "]";
    }

private:
    string ver;
    size_t k;
};

// Handles CLI parsing, index building, query execution and timing
class QueryProcessor
{
public:
    QueryProcessor(int argc, char *argv[]) { parseArgs(argc, argv); }

    void run()
    {
        auto start = chrono::high_resolution_clock::now();

        string sep(70, '=');
        cout << sep << "\n"
             << "Memory-Efficient Versioned File Indexer\n"
             << "Aarin Sheth | Roll No. 230013\n"
             << sep << "\n"
             << "Query type : " << queryType << "\n"
             << "Buffer     : " << bufKB << " KB (" << bufBytes << " bytes)\n\n";

        Tokenizer tok;
        if (queryType == "word" || queryType == "top")
        {
            indexFile(file, version, tok); // 3-arg overload
        }
        else
        {
            indexFile(file1, ver1, bufBytes, tok); // 4-arg overload
            indexFile(file2, ver2, bufBytes, tok);
        }

        // normalise word to lowercase
        for (char &c : word)
            c = (char)tolower((unsigned char)c);

        unique_ptr<Query> q = makeQuery();
        cout << "\n[Query] " << q->desc() << "\n";
        q->execute(idx);

        double elapsed = chrono::duration<double>(chrono::high_resolution_clock::now() - start).count();
        cout << "\nBuffer size (KB): " << bufKB << "\n"
             << "Total execution time (s): " << fixed << setprecision(6) << elapsed << "\n";
    }

private:
    string file, file1, file2;
    string version, ver1, ver2;
    string queryType, word;
    size_t bufKB = 512, bufBytes = 512 * 1024, topK = 10;
    VersionedIndex idx;

    long long safeStoll(const string &s, const string &flag)
    {
        size_t pos;
        long long v;
        try
        {
            v = stoll(s, &pos);
        }
        catch (invalid_argument &)
        {
            throw runtime_error(flag + " needs a number, got: " + s);
        }
        catch (out_of_range &)
        {
            throw runtime_error(flag + " value out of range: " + s);
        }
        if (pos != s.size())
            throw runtime_error(flag + " needs a pure integer, got: " + s);
        return v;
    }

    void parseArgs(int argc, char *argv[])
    {
        for (int i = 1; i < argc; i++)
        {
            string a = argv[i];
            auto nxt = [&]() -> string
            {
                if (i + 1 >= argc)
                    throw runtime_error("Missing value after " + a);
                return argv[++i];
            };

            if (a == "--file")
                file = nxt();
            else if (a == "--file1")
                file1 = nxt();
            else if (a == "--file2")
                file2 = nxt();
            else if (a == "--version")
                version = nxt();
            else if (a == "--version1")
                ver1 = nxt();
            else if (a == "--version2")
                ver2 = nxt();
            else if (a == "--query")
                queryType = nxt();
            else if (a == "--word")
                word = nxt();
            else if (a == "--top")
            {
                string v = nxt();
                long long p = safeStoll(v, "--top");
                if (p <= 0)
                    throw runtime_error("--top must be >= 1, got: " + v);
                topK = (size_t)p;
            }
            else if (a == "--buffer")
            {
                string v = nxt();
                long long p = safeStoll(v, "--buffer");
                if (p < 256 || p > 1024)
                    throw runtime_error("--buffer must be 256-1024 KB, got: " + v);
                bufKB = (size_t)p;
                bufBytes = bufKB * 1024;
            }
            else
                throw runtime_error("Unknown argument: " + a);
        }
        validate();
    }

    void validate()
    {
        if (queryType != "word" && queryType != "diff" && queryType != "top")
            throw runtime_error("--query must be: word | diff | top");
        if (queryType == "word" && (file.empty() || version.empty() || word.empty()))
            throw runtime_error("word query needs --file --version --word");
        if (queryType == "top" && (file.empty() || version.empty()))
            throw runtime_error("top query needs --file --version");
        if (queryType == "diff")
        {
            if (ver1 == ver2)
                throw runtime_error("--version1 and --version2 must be different");
            if (file1.empty() || ver1.empty() || file2.empty() || ver2.empty() || word.empty())
                throw runtime_error("diff query needs --file1 --version1 --file2 --version2 --word");
        }
    }

    // overload A - uses default buffer size
    void indexFile(const string &path, const string &ver, const Tokenizer &tok)
    {
        indexFile(path, ver, bufBytes, tok);
    }

    // overload B - explicit buffer size
    void indexFile(const string &path, const string &ver, size_t bytes, const Tokenizer &tok)
    {
        cout << "Indexing '" << path << "' as version '" << ver << "' ... ";
        cout.flush();
        BufferedFileReader reader(path, bytes);
        idx.build(ver, reader, tok);
        cout << "done\n";
    }

    unique_ptr<Query> makeQuery()
    {
        if (queryType == "word")
            return make_unique<WordQuery>(version, word);
        if (queryType == "diff")
            return make_unique<DiffQuery>(ver1, ver2, word);
        return make_unique<TopKQuery>(version, topK);
    }
};

int main(int argc, char *argv[])
{
    if (argc < 2)
    {
        cerr << "Usage:\n"
             << "  analyzer --file <f> --version <v> --buffer <kb> --query word --word <w>\n"
             << "  analyzer --file <f> --version <v> --buffer <kb> --query top --top <k>\n"
             << "  analyzer --file1 <f1> --version1 <v1> --file2 <f2> --version2 <v2> --buffer <kb> --query diff --word <w>\n";
        return 1;
    }
    try
    {
        QueryProcessor qp(argc, argv);
        qp.run();
        return 0;
    }
    catch (exception &e)
    {
        cerr << "[ERROR] " << e.what() << "\n";
        return 1;
    }
}
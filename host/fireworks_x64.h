// R1: only header-defined infrastructure contracts. Other closed functions abort.
#include "CvGameCoreDLLPCH.h"
#include <FireWorks/FString.h>
#include <FireWorks/FTimer.h>
#include <FireWorks/FCrc32.h>
#include <FireWorks/FAutoArchive.h>
#include "r1_journal.h"

FCriticalSection::FCriticalSection() { r1_call("FCriticalSection::FCriticalSection"); InitializeCriticalSection(&m_kCriticalSection); }
FCriticalSection::~FCriticalSection() { r1_call("FCriticalSection::~FCriticalSection"); DeleteCriticalSection(&m_kCriticalSection); }
void FCriticalSection::Enter() { r1_call("FCriticalSection::Enter"); EnterCriticalSection(&m_kCriticalSection); }
void FCriticalSection::Leave() { r1_call("FCriticalSection::Leave"); LeaveCriticalSection(&m_kCriticalSection); }
bool FCriticalSection::Try() { r1_call("FCriticalSection::Try"); return TryEnterCriticalSection(&m_kCriticalSection) != 0; }

FStringA::FStringAData* FStringA_GetStringInitData() {
    r1_call("FStringA_GetStringInitData");
    static struct { FStringA::FStringAData header; char data[1]; } empty = { {0, 0, 0, 1}, {0} };
    return &empty.header;
}
FStringW::FStringWData* FStringW_GetStringInitData() {
    r1_call("FStringW_GetStringInitData");
    static struct { FStringW::FStringWData header; wchar_t data[1]; } empty = { {0, 0, 0, 1}, {0} };
    return &empty.header;
}

__int64 FTimer::m_qMark = 0;
__int64 FTimer::m_qRate = 0;
double FTimer::m_fFreq = 0;
double FTimer::Read(__int64 offset) {
    r1_call("FTimer::Read", offset ? "[\"counter offset\"]" : "[0]");
    LARGE_INTEGER now, rate;
    if (!QueryPerformanceCounter(&now) || !QueryPerformanceFrequency(&rate) || rate.QuadPart <= 0)
        r1_unsupported("FTimer::Read.QueryPerformanceCounter");
    if (!m_qRate) { m_qMark = now.QuadPart; m_qRate = rate.QuadPart; m_fFreq = 1.0 / m_qRate; }
    return (now.QuadPart - (offset ? offset : m_qMark)) * m_fFreq;
}

FCRC g_CRC32;
FCRC::FCRC(dword polynomial) : m_polynomial(polynomial), m_magic(0) {
    r1_call("FCRC::FCRC");
    // m_magic is unused by Calc; the other CRC operations remain abort-only.
    for (unsigned i = 0; i < 256; ++i) {
        dword crc = i;
        for (int bit = 0; bit < 8; ++bit) crc = (crc >> 1) ^ ((crc & 1) ? polynomial : 0);
        m_table[i] = crc;
    }
}

// Both owning STL containers are initialized/destroyed by the compiler.
FAutoArchive::FAutoArchive() { r1_call("FAutoArchive::FAutoArchive"); }
FAutoArchive::~FAutoArchive() { r1_call("FAutoArchive::~FAutoArchive"); }
FCRC::~FCRC() {} // owns only its inline table
dword FCRC::Calc(const void* buffer, int size, dword crc) const {
    if (size < 0 || (!buffer && size)) r1_unsupported("FCRC::Calc.invalid_buffer");
    r1_call("FCRC::Calc");
    const byte* data = static_cast<const byte*>(buffer);
    for (int i = 0; i < size; ++i) crc = (crc >> 8) ^ m_table[(crc ^ data[i]) & 255];
    return crc; // FCrc32.h specifies the uncomplemented, chainable accumulator.
}

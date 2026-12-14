// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// Model sederhana LoyaltyRewardToken TANPA ERC-721.
/// Hanya memuat logika yang diberi assert: merchant, reward, dan saldo poin.
contract LoyaltyRewardCore {
    address public owner;

    struct Merchant { uint256 id; bool terdaftar; }

    mapping(uint256 => Merchant) public daftarMerchant;
    uint256[] public listIdMerchant;
    uint256[] public listTokenIdReward;
    mapping(address => uint256) public saldoPoinCustomer;
    mapping(address => bool) public customerTerdaftar;
    mapping(uint256 => address) private pemilikToken; // pengganti ownerOf (_safeMint disederhanakan)
    uint256 private nextTokenId = 1;

    constructor() { owner = msg.sender; }

    modifier onlyOwner() { require(msg.sender == owner, "Hanya owner"); _; }

    function daftarCustomerBaru() external { customerTerdaftar[msg.sender] = true; }

    function tambahMerchant(uint256 _id) external onlyOwner {
        require(daftarMerchant[_id].id == 0, "ID Merchant sudah terdaftar");
        uint256 jumlahSebelumnya = listIdMerchant.length;
        daftarMerchant[_id] = Merchant({id: _id, terdaftar: true});
        listIdMerchant.push(_id);
        assert(listIdMerchant.length == jumlahSebelumnya + 1);   // INVARIANSI A
        assert(daftarMerchant[_id].id == _id);                   // INVARIANSI B
    }

    function berikanReward(address _customer, uint256 _merchantId, uint256 _jumlahLRT)
        external onlyOwner returns (uint256)
    {
        require(customerTerdaftar[_customer], "Customer belum terdaftar");
        require(daftarMerchant[_merchantId].id != 0, "Merchant tidak ada");
        require(_jumlahLRT > 0, "Jumlah harus > 0");

        uint256 tokenId = nextTokenId;
        pemilikToken[tokenId] = _customer;                       // pengganti _safeMint
        assert(pemilikToken[tokenId] == _customer);              // INVARIANSI 1

        nextTokenId++;
        assert(nextTokenId == tokenId + 1);                      // INVARIANSI 2

        listTokenIdReward.push(tokenId);
        assert(listTokenIdReward[listTokenIdReward.length - 1] == tokenId); // INVARIANSI 3

        {
            uint256 saldoSebelumnya = saldoPoinCustomer[_customer];
            saldoPoinCustomer[_customer] += _jumlahLRT;
            assert(saldoPoinCustomer[_customer] == saldoSebelumnya + _jumlahLRT); // INVARIANSI 4
        }
        return tokenId;
    }

    function tukarPoin(uint256 _jumlahPoin) external {
        require(customerTerdaftar[msg.sender], "Customer belum terdaftar");
        require(_jumlahPoin > 0, "Jumlah poin harus > 0");
        require(saldoPoinCustomer[msg.sender] >= _jumlahPoin, "Saldo tidak cukup");

        uint256 saldoSebelumnya = saldoPoinCustomer[msg.sender];
        saldoPoinCustomer[msg.sender] -= _jumlahPoin;
        assert(saldoPoinCustomer[msg.sender] == saldoSebelumnya - _jumlahPoin); // INVARIANSI 5
        assert(saldoPoinCustomer[msg.sender] < saldoSebelumnya);                // INVARIANSI 6
    }
}
